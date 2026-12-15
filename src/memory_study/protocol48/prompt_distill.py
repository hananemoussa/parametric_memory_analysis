"""Mistral prompt distillation using the pinned upstream objective."""
import __future__
import ast
import fcntl
import random
import re
import time
from collections import defaultdict
from contextlib import nullcontext
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import torch
from peft import LoraConfig, get_peft_model, get_peft_model_state_dict, set_peft_model_state_dict
from torch.nn import functional as F

from .benchmark72 import SEED, STUDY
from .lift_train import TARGETS, LiftTrainer
from .reader import BASE_STATE, torch_atomic
from .store import CONFIG, ROOT, RUN, Records, digest, read_jsonl, sha


UPSTREAM = "2b72919a0836f97115f0396ee753bd284c8d91d6"
RECIPE = dict(rank=128, alpha=256, lr=1e-5, weight_decay=.1, clip=1., temperature=2.,
              sample_temperature=1.5, top_k=50, epochs=5, batch=4, max_answer=512,
              max_questions=128, passage_limit=8, precision="bf16", warmup_ratio=.1,
              upstream=UPSTREAM, seed=SEED)


@lru_cache(maxsize=1)
def upstream_functions():
    script = ROOT / "third_party/prompt-distillation/training/train_student.py"
    contents = script.read_bytes()
    if sha(contents) != "27f7a879ca8a6754fcfc202de4fa0e37fb1d66a41427592e42ffb5663695aa95":
        raise ValueError("Upstream prompt-distillation source checksum changed")
    names = {"compute_logit_loss", "update_lr"}
    body = [node for node in ast.parse(contents).body if isinstance(node, ast.FunctionDef) and node.name in names]
    namespace = dict(torch=torch, F=F, IGNORE_INDEX=-100, nullcontext=nullcontext)
    exec(compile(ast.Module(body=body, type_ignores=[]), str(script), "exec",
                 flags=__future__.annotations.compiler_flag), namespace)
    return namespace["compute_logit_loss"], namespace["update_lr"]


def source_catalog():
    root = STUDY / "manifests"
    files = sorted(root.glob("lift*sources.jsonl"))
    paths = [path for path in files if path.name in ("lift_sources.jsonl", "lift_revision_sources.jsonl", "lift_dated_sources.jsonl")]
    rules = root / "rulearena/writer/sources.jsonl"
    if rules.is_file():
        from .benchmark72_rulearena import authorized

        item, = read_jsonl(rules)
        if authorized(item):
            paths.append(rules)
    return {r["source_hash"]: r for path in paths for r in read_jsonl(path)}


def select_questions(doc, corpus):
    by_paragraph = defaultdict(list)
    seen = set()
    batches = [list(part["pairs"]) for part in corpus["sentences"]]
    order = list(range(len(batches)))
    random.Random(f'{SEED}:{doc["source_hash"]}').shuffle(order)
    for depth in range(max(map(len, batches), default=0)):
        for index in order:
            if depth >= len(batches[index]):
                continue
            sentence = corpus["sentences"][index]
            question = batches[index][depth]["question"].strip()
            key = re.sub(r"[^\w]+", " ", question.casefold()).strip()
            paragraph = sentence["paragraph"]
            if not key or key in seen or (doc["source_id"].startswith("musique/")
                                          and len(by_paragraph[paragraph]) >= RECIPE["passage_limit"]):
                continue
            seen.add(key)
            by_paragraph[paragraph].append((question, paragraph, sentence["span"][0]))
    chosen = []
    paragraphs = sorted(by_paragraph)
    limit = RECIPE["max_questions"]
    if len(paragraphs) > limit:
        paragraphs = [paragraphs[i * (len(paragraphs) - 1) // (limit - 1)] for i in range(limit)]
    for depth in range(max(map(len, by_paragraph.values()), default=0)):
        for paragraph in paragraphs:
            if depth < len(by_paragraph[paragraph]):
                chosen.append(by_paragraph[paragraph][depth])
                if len(chosen) == limit:
                    return chosen
    return chosen


def prompt(tokenizer, question, text=None):
    content = question if text is None else f"Source:\n{text}\n\n{question}"
    return tokenizer.apply_chat_template([{"role": "user", "content": content}], tokenize=True,
                                         add_generation_prompt=True)


def question_prompts(tokenizer, doc, questions):
    text = doc["text"]
    students = [prompt(tokenizer, question) for question, _, _ in questions]
    budget = CONFIG["context"] - RECIPE["max_answer"]
    longest = max(range(len(students)), key=lambda index: len(students[index]))
    if len(prompt(tokenizer, questions[longest][0], text)) <= budget:
        contexts = [(0, len(text))]
        anchors = None
    else:
        offsets = tokenizer(text, add_special_tokens=False, return_offsets_mapping=True)["offset_mapping"]
        size = budget - len(students[longest]) - 64
        cuts = [0] + [offsets[i][0] for i in range(size, len(offsets), size)] + [len(text)]
        contexts = list(zip(cuts, cuts[1:]))
        anchors = []
        cursor = 0
        for paragraph in re.split(r"\n[ \t]*\n", text):
            stripped = paragraph.strip()
            if stripped:
                position = text.index(stripped, cursor)
                anchors.append(position)
                cursor = position + len(stripped)
    plans = []
    covered = set()
    for (question, paragraph, offset), student in zip(questions, students):
        position = anchors[paragraph] + offset if anchors is not None else 0
        interval = next((interval for interval in contexts if interval[0] <= position < interval[1]), None)
        if interval is None:
            raise ValueError("PD question lies outside its frozen source")
        teacher = prompt(tokenizer, question, text[slice(*interval)])
        if len(teacher) > budget:
            raise ValueError("PD teacher prompt exceeds the full answer budget")
        plans.append((teacher, student, interval))
        covered.add(interval)
    if covered != set(contexts):
        raise ValueError("PD question selection leaves a source segment uncovered")
    return plans


class SelectedLogits:
    """Project only the positions the unmodified upstream loss will index."""

    def __init__(self, backbone, teacher_cache_limit=1024**3):
        self.backbone = backbone
        self.teacher_cache_limit = teacher_cache_limit
        self.teacher_cache = {}
        self.cached_bytes = 0
        self.teacher_seconds = 0.
        self.example = None

    def disable_adapter(self):
        return self.backbone.disable_adapter()

    def eval(self):
        self.backbone.eval()

    def forward(self, ids):
        def select(mask):
            frozen = not torch.is_grad_enabled()
            saved = self.teacher_cache.get(self.example) if frozen else None
            if saved is not None:
                return saved.to(ids.device)
            indices = mask[0].nonzero(as_tuple=True)[0]
            start = time.perf_counter()
            scores = self.backbone(input_ids=ids, logits_to_keep=indices, use_cache=False).logits[0]
            if frozen:
                size = scores.numel() * scores.element_size()
                if self.cached_bytes + size <= self.teacher_cache_limit:
                    self.teacher_cache[self.example] = scores.detach().cpu()
                    self.cached_bytes += size
                if scores.is_cuda:
                    torch.cuda.synchronize()
                self.teacher_seconds += time.perf_counter() - start
            return scores

        class Logits:
            def __getitem__(self, mask):
                return select(mask)

        return SimpleNamespace(logits=Logits())


def aligned_batch(device, teacher, student, answer):
    def tokens(values):
        return torch.tensor([values], device=device, dtype=torch.long)

    if not teacher or not student or not answer:
        raise ValueError("Empty PD prompt or answer trajectory")
    return dict(teacher_seqs=tokens(teacher + answer), student_seqs=tokens(student + answer),
                teacher_masks=tokens([0] * len(teacher) + [1] * len(answer)).bool(),
                student_labels=tokens([-100] * len(student) + answer))


class PromptDistiller(LiftTrainer):
    method = "pd"

    def __init__(self, reader):
        self.reader = reader
        self.rank = RECIPE["rank"]
        self.model = get_peft_model(reader.model, LoraConfig(r=self.rank, lora_alpha=RECIPE["alpha"],
                                    lora_dropout=0, bias="none", target_modules=list(TARGETS),
                                    task_type="CAUSAL_LM"), autocast_adapter_dtype=True)
        reader.model = self.model
        self.index = Records(RUN / "synthesis/lift_index.sqlite")
        self.corpora = Records(RUN / "synthesis/lift.sqlite")
        self.trajectories = Records(STUDY / "training/pd_trajectories.sqlite")
        self.runtime = dict(torch=str(torch.__version__), code=sha(Path(__file__).read_bytes()),
                            rank=self.rank, modules=TARGETS)
        self.parameters = [p for p in self.model.parameters() if p.requires_grad]
        if len(self.parameters) != 2 * len(TARGETS) * self.model.config.num_hidden_layers:
            raise ValueError("PD adapter does not cover all attention and MLP projections")
        self.initial = {k: p.detach().cpu().clone() for k, p in get_peft_model_state_dict(self.model).items()}
        self.active = None

    def trajectory(self, context):
        key = digest([BASE_STATE, context, RECIPE["sample_temperature"], RECIPE["top_k"], RECIPE["max_answer"], SEED])
        path = STUDY / "training/pd_trajectories.lock"
        with path.open("a") as lock:
            fcntl.lockf(lock, fcntl.LOCK_EX, 1, int(key[:6], 16))
            return self._trajectory(context, key)

    def _trajectory(self, context, key):
        previous = self.trajectories.get(key)
        if previous:
            return previous
        started = time.perf_counter()
        self.model.eval()
        with torch.random.fork_rng(devices=[self.model.device.index]), self.model.disable_adapter(), torch.inference_mode():
            torch.manual_seed(int(key[:15], 16))
            ids = torch.tensor([context], device=self.model.device)
            generated = self.model.generate(input_ids=ids, attention_mask=torch.ones_like(ids), do_sample=True,
                                            temperature=RECIPE["sample_temperature"], top_k=RECIPE["top_k"], top_p=1.,
                                            max_new_tokens=RECIPE["max_answer"], use_cache=True,
                                            pad_token_id=self.reader.tok.eos_token_id)
            answer = generated[0, len(context):].tolist()
        if not answer:
            raise ValueError("Mistral produced no PD answer tokens")
        return self.trajectories.add(key, dict(key=key, tokens=answer, seconds=time.perf_counter() - started))

    def train_docs(self, documents, parent=None, *, fixture=False):
        corpora = [self.corpus(doc["source_hash"]) for doc in documents]
        if not all(corpora):
            raise ValueError("PD requires complete source-only LIFT question corpora")
        refs = [r["key"] for r in corpora]
        key = digest(dict(base=BASE_STATE, method=self.method, recipe=RECIPE, runtime=self.runtime,
                          syntheses=refs, parent=parent["key"] if parent else None, fixture=fixture))
        lock_path = STUDY / "training/pd.lock"
        target = ROOT / ".cache/protocol48_states/pd" / (key + ".pt")
        with lock_path.open("a") as lock:
            fcntl.lockf(lock, fcntl.LOCK_EX, 1, int(key[:6], 16))
            existing = self.reader.write_log.get(key)
            if existing and target.is_file():
                return existing
            examples, intervals, trajectory_seconds = [], {}, 0.
            for doc, corpus in zip(documents, corpora):
                questions = select_questions(doc, corpus)
                if not questions or sha(doc["text"].encode()) != doc["source_hash"]:
                    raise ValueError("PD question corpus/source identity failed")
                prompts = question_prompts(self.reader.tok, doc, questions)
                if fixture:
                    prompts = prompts[:RECIPE["batch"]]
                intervals[doc["source_hash"]] = sorted({interval for _, _, interval in prompts})
                for teacher, student, _ in prompts:
                    stored = self.trajectory(teacher)
                    trajectory_seconds += stored["seconds"]
                    examples.append((teacher, student, stored["tokens"]))
            training = self.distill(examples, parent, fixture)
            torch_atomic(target, {k: p.detach().cpu() for k, p in get_peft_model_state_dict(self.model).items()})
            self.active = key
            return self.reader.write_log.add(key, dict(training, key=key, path=str(target), method=self.method,
                status="COMPLETE", fixture=fixture, source_hashes=[d["source_hash"] for d in documents],
                parent=parent["key"] if parent else None, syntheses=refs, rank=self.rank, alpha=RECIPE["alpha"],
                trajectory_seconds=trajectory_seconds, seconds=training["training_seconds"] + trajectory_seconds,
                source_intervals=intervals, disk_bytes=target.stat().st_size))

    def distill(self, examples, parent, fixture):
        compute, update_lr = upstream_functions()
        if parent:
            self.load(parent)
        else:
            set_peft_model_state_dict(self.model, self.initial)
        self.active = None
        self.model.train()
        model = SelectedLogits(self.model)
        optimizer = torch.optim.AdamW(self.parameters, lr=RECIPE["lr"], weight_decay=RECIPE["weight_decay"])
        batch = RECIPE["batch"]
        max_steps = RECIPE["epochs"] * ((len(examples) + batch - 1) // batch)
        hp = SimpleNamespace(learning_rate=RECIPE["lr"], warmup_steps=int(RECIPE["warmup_ratio"] * max_steps), decay=True)
        rng = torch.Generator().manual_seed(SEED)
        steps = 0
        losses = []
        started = time.perf_counter()
        for _ in range(RECIPE["epochs"]):
            order = torch.randperm(len(examples), generator=rng).tolist()
            for at in range(0, len(order), batch):
                group = order[at:at + batch]
                update_lr(steps, optimizer, {}, hp, False, max_steps)
                optimizer.zero_grad(set_to_none=True)
                total = torch.zeros((), device=self.model.device)
                for index in group:
                    model.example = index
                    data = aligned_batch(self.model.device, *examples[index])
                    with torch.autocast("cuda", dtype=torch.bfloat16):
                        loss = compute(data, model, "student_base", RECIPE["temperature"]).mean() / len(group)
                    loss.backward()
                    total.add_(loss.detach())
                torch.nn.utils.clip_grad_norm_(self.parameters, RECIPE["clip"], error_if_nonfinite=True)
                optimizer.step()
                losses.append(float(total))
                steps += 1
                if fixture and steps >= 2:
                    break
            if fixture and steps >= 2:
                break
        self.model.eval()
        torch.cuda.synchronize()
        return dict(pairs=len(examples), steps=steps, loss=sum(losses) / len(losses),
                    training_seconds=time.perf_counter() - started, teacher_forward_seconds=model.teacher_seconds,
                    peak_gpu_bytes=torch.cuda.max_memory_reserved())


def smoke():
    from . import reader
    from .benchmark72 import write_json
    from .benchmark72_run import load
    from .score import longbench_f1

    marker = STUDY / "pd_smoke.json"
    if marker.is_file():
        return
    reader.RUN = STUDY
    worker = reader.Reader("b72-pd-smoke")
    trainer = PromptDistiller(worker)
    docs = [d for d in source_catalog().values() if d["source_id"].startswith(("qasper/", "multifieldqa_en/"))
            and trainer.index.get(d["source_hash"])]
    doc = min(docs, key=lambda d: (len(d["text"]), d["source_id"]))
    state = trainer.train_docs([doc], fixture=True)
    saved = torch.load(state["path"], map_location="cpu", weights_only=True)
    assert any(not torch.equal(v, trainer.initial[k]) for k, v in saved.items()), "PD update changed no factors"
    trainer.active = None
    trainer.load(state)
    _, rows = load(doc["source_id"].split("/", 1)[0])
    row = next(r for r in rows if r["source_id"] == doc["source_id"])
    ids, limit, _ = worker.serialize(row, None)
    inputs = torch.tensor([ids], device=worker.model.device)
    with torch.inference_mode():
        fitted = worker.model(input_ids=inputs, logits_to_keep=1, use_cache=False).logits
        with worker.model.disable_adapter():
            original = worker.model(input_ids=inputs, logits_to_keep=1, use_cache=False).logits
    assert not torch.equal(fitted, original), "PD reloaded adapter has no effect on the held-out prompt"
    tokens = worker._generate([(ids, "")], None, min(limit, 24))[0]
    assert tokens, "PD held-out evaluation produced no tokens"
    result = dict(status="COMPLETE", recipe=UPSTREAM, source=doc["source_id"], pairs=state["pairs"],
                  steps=state["steps"], loss=state["loss"], evaluation_tokens=len(tokens),
                  peak_gpu_bytes=state["peak_gpu_bytes"],
                  trajectory_seconds=state["trajectory_seconds"], training_seconds=state["training_seconds"],
                  adapter_changed_logits=True,
                  smoke_f1=longbench_f1(worker.tok.decode(tokens, skip_special_tokens=True), row["answers"]))
    write_json(marker, result)
    Path(state["path"]).unlink(missing_ok=True)
    print(result, flush=True)


if __name__ == "__main__":
    smoke()
