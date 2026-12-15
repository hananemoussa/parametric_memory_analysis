"""Dense EntiGraph CPT with replay interleaving and lossless FP32 continuation."""
import argparse
import functools
import math
import os
from pathlib import Path

from .entigraph_replay import file_sha, read_manifest
from .store import CONFIG, ROOT, RUN, Records, canonical, digest, seed_hash, sha, snapshot


def learning_rate(step, steps, peak):
    warmup = math.floor(.05 * steps)
    if step < warmup:
        return peak * (step + 1) / warmup
    return peak * .5 * (1 + math.cos(math.pi * (step-warmup)/(steps-warmup)))


def replay_schedule(number):
    result = []
    for i in range(number):
        result.append(("synthetic", i))
        if (i+1) % 9 == 0 or i+1 == number:
            result.append(("replay", i//9))
    return result


def pack(tokenizer, corpus):
    maximum = CONFIG["entigraph"]["pack"]
    pending = []
    records = []
    for text in corpus:
        pending.extend(tokenizer.encode(text, add_special_tokens=False))
        pending.append(tokenizer.eos_token_id)
        while len(pending) >= maximum:
            records.append(pending[:maximum])
            pending = pending[maximum:]
    if pending:
        records.append(pending)
    return records


def groups(values, batch):
    return [values[i:i+batch] for i in range(0,len(values),batch)]


def inputs(source_hashes):
    ref, replay = read_manifest(verify=int(os.environ.get("RANK", "0")) == 0)
    index = Records(RUN/"synthesis/entigraph_index.sqlite")
    store = Records(RUN/"synthesis/entigraph.sqlite")
    synthesized = []
    for key in source_hashes:
        entry = index.get(key)
        item = store.get(entry["key"]) if entry else None
        if not item or item["status"] != "COMPLETE":
            raise RuntimeError(f"Pending EntiGraph synthesis {key}")
        synthesized.append(item)
    return synthesized, replay, ref


def replay_sequences(tokens, start, count, width):
    available = math.ceil(len(tokens) / width)
    positions = ((start + i) % available for i in range(count))
    return [tokens[index * width:(index + 1) * width].tolist() for index in positions]


def fixture_readout(model, tokenizer, device):
    import torch
    from .score import exact

    model.eval()
    question = "Which station is Project Winopa assigned to? Give only the station name."
    prompt = tokenizer.apply_chat_template([{"role": "user", "content": question}],
                                           tokenize=True, add_generation_prompt=True)
    ids = torch.tensor([prompt], device=device)
    answer = []
    with torch.no_grad():
        for _ in range(12):
            logits = model(input_ids=ids, attention_mask=torch.ones_like(ids), use_cache=False).logits
            token = logits[:, -1:].argmax(dim=-1)
            torch.distributed.broadcast(token, src=0)
            if token.item() == tokenizer.eos_token_id:
                break
            answer.append(token.item())
            ids = torch.cat((ids, token), dim=-1)
    text = tokenizer.decode(answer, skip_special_tokens=True)
    return dict(completion_tokens=len(answer), strict_fixture_correct=exact(text, "Delona"))


def train(source_hashes, parent=None, *, fixture=False):
    if fixture:
        expected = sha(b"Project Winopa is assigned to station Delona. Its launch date is 2044-11-12.")
        if parent is not None or source_hashes != [expected]:
            raise ValueError("Non-scored smoke test requires the frozen EntiGraph fixture")
    synthesized, replay, ref = inputs(source_hashes)
    import torch
    import torch.distributed as distributed
    from torch.distributed.fsdp import FullyShardedDataParallel as FSDP
    from torch.distributed.fsdp import FullStateDictConfig, MixedPrecision, ShardingStrategy, StateDictType
    from torch.distributed.fsdp.wrap import transformer_auto_wrap_policy
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from transformers.models.mistral.modeling_mistral import MistralDecoderLayer

    config = CONFIG["entigraph"]
    distributed.init_process_group("nccl")
    rank, world = distributed.get_rank(), distributed.get_world_size()
    local_rank = int(os.environ["LOCAL_RANK"])
    device = torch.device("cuda", local_rank)
    torch.cuda.set_device(device)
    torch.manual_seed(CONFIG["seed"])
    tokenizer = AutoTokenizer.from_pretrained(snapshot("base"), local_files_only=True)
    raw_model = AutoModelForCausalLM.from_pretrained(snapshot("base"), local_files_only=True,
                                                   torch_dtype=torch.float32, attn_implementation="sdpa")
    if parent:
        raw_model.load_state_dict(torch.load(parent, map_location="cpu", weights_only=True, mmap=True))
    raw_model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant":False})
    model = FSDP(raw_model, device_id=device, sharding_strategy=ShardingStrategy.FULL_SHARD,
                 auto_wrap_policy=functools.partial(transformer_auto_wrap_policy,
                                                     transformer_layer_cls={MistralDecoderLayer}),
                 mixed_precision=MixedPrecision(param_dtype=torch.bfloat16, reduce_dtype=torch.float32,
                                                buffer_dtype=torch.bfloat16),
                 use_orig_params=True)
    if any(p.dtype != torch.float32 for p in model.parameters()):
        raise ValueError("EntiGraph FP32 masters missing")
    model.train()
    synthetic = pack(tokenizer, [text for item in synthesized
                                for text in [item["summary"], *[r["raw"] for r in item["relations"]]]])
    replay_width = config["pack"]
    replay_sequence_count = math.ceil(len(replay) / replay_width)
    if tokenizer.eos_token_id != ref["eos_token_id"]:
        raise ValueError("Replay tokenizer EOS changed")
    if replay_sequence_count < config["batch"] or not synthetic:
        raise ValueError("Insufficient frozen replay or synthetic sequences")
    batch = config["batch"]
    generator = torch.Generator().manual_seed(CONFIG["seed"])
    epoch_orders = [torch.randperm(len(synthetic),generator=generator).tolist() for _ in range(config["epochs"])]
    epoch_steps = [group for epoch in epoch_orders for group in groups(epoch,batch)]
    schedule = replay_schedule(len(epoch_steps))
    replay_pointer = int.from_bytes(seed_hash("entigraph-replay-pointer",*source_hashes),"big") % replay_sequence_count
    optimizer = torch.optim.AdamW(model.parameters(),lr=config["peak_lr"],betas=(.9,.999),eps=1e-8,weight_decay=.01)
    tokens = {"synthetic":0,"replay":0}
    stream = []
    try:
        for step,(kind,index) in enumerate(schedule):
            if kind == "synthetic":
                examples = [synthetic[i] for i in epoch_steps[index]]
            else:
                examples = replay_sequences(replay, replay_pointer + batch * index, batch, replay_width)
            usable = sum(max(len(row)-1,0) for row in examples)
            if not usable:
                raise ValueError("No supervised tokens in optimizer step")
            tokens[kind] += usable
            for group in optimizer.param_groups:
                group["lr"] = learning_rate(step,len(schedule),config["peak_lr"])
            optimizer.zero_grad(set_to_none=True)
            for offset in range(0,len(examples),world):
                i = offset + rank
                real = i < len(examples) and len(examples[i]) > 1
                sequence = examples[i] if real else [tokenizer.eos_token_id] * 2
                ids = torch.tensor([sequence],device=device)
                output = model(input_ids=ids,attention_mask=torch.ones_like(ids),labels=ids,use_cache=False)
                scale = world*(len(sequence)-1)/usable if real else 0.0
                (output.loss*scale).backward()
            model.clip_grad_norm_(1.0)
            optimizer.step()
            stream.append(dict(step=step,kind=kind,examples=len(examples),tokens=usable,
                               lr=optimizer.param_groups[0]["lr"]))
        if fixture:
            del optimizer
            torch.cuda.empty_cache()
            readout = fixture_readout(model, tokenizer, device)
            if rank == 0:
                print(canonical(dict(status="COMPLETE", fixture=True, world_size=world, master_dtype="float32",
                                     replay_sha256=ref["sha256"], steps=stream, tokens=tokens,
                                     peak_gpu_bytes=torch.cuda.max_memory_allocated(), **readout)), flush=True)
            return
        with FSDP.state_dict_type(model,StateDictType.FULL_STATE_DICT,
                                  FullStateDictConfig(offload_to_cpu=True,rank0_only=True)):
            state = model.state_dict()
        if rank == 0:
            initial = file_sha(Path(parent)) if parent else CONFIG["base"]["revision"]
            key = digest(dict(base=initial,syntheses=[item["key"] for item in synthesized],
                              config=config,replay=ref,seed=CONFIG["seed"],code=sha(Path(__file__).read_bytes())))
            directory = ROOT/".cache/protocol48_states/entigraph"
            directory.mkdir(parents=True,exist_ok=True)
            path=directory/f"{key}.pt"
            tmp=directory/f"{key}.{os.getpid()}.tmp"
            try:
                torch.save(state, tmp)
                tmp.replace(path)
            finally:
                tmp.unlink(missing_ok=True)
            Records(RUN/"writes/entigraph.sqlite").add(key, dict(key=key,method="entigraph",status="COMPLETE",
                         source_hashes=source_hashes, parent_sha256=initial if parent else None,
                         parent_key=Path(parent).stem if parent else None,
                         serialized_dtype="float32",tokens=tokens,
                         steps=stream,global_batch=batch,world_size=world,disk_bytes=path.stat().st_size,path=str(path)))
    finally:
        distributed.destroy_process_group()


if __name__ == "__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("source_hashes",nargs="+")
    cli.add_argument("--parent")
    cli.add_argument("--fixture", action="store_true")
    args=cli.parse_args()
    train(args.source_hashes,args.parent, fixture=args.fixture)
