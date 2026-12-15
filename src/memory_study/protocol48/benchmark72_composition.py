"""Composition and revision readouts over benchmark-derived sources."""
import json
from contextlib import contextmanager

from .benchmark72 import STUDY, save, source
from .benchmark72_run import group, load
from .store import digest


def design():
    return json.loads((STUDY / "manifests/qasper/design.json").read_text())


def freeze_qasper():
    sources, rows = load("qasper")
    layout = design()
    qasper_cohort("qasper_composition", sources, rows, layout["titles"], layout["collections"],
                 [(1, 2, 4)] * len(layout["collections"]))


def qasper_cohort(name, sources, rows, titles, collections, loads):
    groups = group(rows, "source_id")
    queries = []
    included = set()
    key = name.replace("_", "-")
    for idx, (collection, sizes) in enumerate(zip(collections, loads)):
        included.update(collection)
        for load_size in sizes:
            for index, sid in enumerate(collection[:load_size]):
                title = titles[sid]["title"]
                for row in groups[sid]:
                    question = f'Answer the following question about the paper "{title}" concisely.\n\n{row["question"]}'
                    clean = {k: v for k, v in row.items() if k not in ("closed_template", "original_template")}
                    queries.append(dict(clean, benchmark="qasper_composition",
                                        question_id=f'{key}/{idx}/{load_size}/{row["question_id"]}',
                                        question=question, episode=f"collection{idx}" if name == "qasper_composition"
                                        else f"{name}/collection{idx}", source_question=row["question_id"],
                                        collection=idx, load_size=load_size, arrival=index,
                                        newly_added=index >= load_size // 2, role=f"{load_size}-papers"))
    save(name, [sources[sid] for sid in included], queries,
         revision=json.loads((STUDY / "manifests/qasper/manifest.json").read_text())["revision"],
         split="test", configuration="official LongBench Qasper questions, title included at every load",
         selection="eight seeded collections of four distinct papers with nested loads" if name == "qasper_composition"
         else "distinct seeded reserve papers and separately reported nested eight-paper pilots")


@contextmanager
def mean_state(reader, parents):
    if len(parents) == 1:
        yield parents[0]
    elif reader.method == "ga":
        from .composition import merge_ga
        with merge_ga(reader.model, parents, "mean") as state:
            yield state
    elif reader.method in ("lift", "pd"):
        from .lift_controlled import merge
        with merge(reader.lift, parents, "mean", method=reader.method) as state:
            yield state
    else:
        import torch
        from safetensors.torch import safe_open

        from .run import load_entigraph_checkpoint
        from .store import snapshot

        parents = sorted(parents, key=lambda item: item["key"])
        dictionaries = [torch.load(p["path"], map_location="cpu", weights_only=True, mmap=True) for p in parents]
        base_files = sorted(snapshot("base").glob("model-*.safetensors"))
        if not base_files:
            raise ValueError("Missing original Mistral weights for dense merge")
        model = reader.model.model
        params = model.state_dict()
        locations = {}
        for path in base_files:
            with safe_open(path, framework="pt", device="cpu") as handle:
                locations.update({name: path for name in handle.keys()})
        try:
            with torch.no_grad():
                for name, target in params.items():
                    if any(name not in parent for parent in dictionaries) or name not in locations:
                        if all(name not in parent for parent in dictionaries):
                            continue
                        raise ValueError(f"Missing common backbone tensor {name}")
                    with safe_open(locations[name], framework="pt", device="cpu") as handle:
                        base = handle.get_tensor(name).to(device=target.device, dtype=torch.float32)
                    delta = torch.zeros_like(base)
                    for checkpoint in dictionaries:
                        delta.add_(checkpoint[name].to(device=target.device, dtype=torch.float32) - base)
                    target.copy_(base + delta.div_(len(parents)))
            yield {"key": digest(["entigraph-mean-fp32", [p["key"] for p in parents]])}
        finally:
            load_entigraph_checkpoint(reader.model, parents[-1])


def read_merges(reader, rows, parents, rules, cutoffs, evidence=None):
    from .benchmark72_merge import merged_state

    if any(parent is None for parent in parents):
        raise ValueError(f"Missing independent {reader.name} adapter for {rows[0]['source_id']}")
    for rule in rules:
        with merged_state(reader, parents, rule, cutoffs) as active:
            condition = f"{reader.name}-{rule}"
            reader.read(rows, condition, active)
            if evidence is not None:
                reader.read(rows, condition + "+evidence", active, evidence)


def qasper(reader, sources, queries, shard, shards, *, merge_rules=(), collections=None, arrivals_only=False, joint_load=None, skip_joint=False):
    collections = collections if collections is not None else design()["collections"]
    panels = group(queries, "collection")
    cutoffs = {}
    for idx in range(shard, len(collections), shards):
        members = [sources[sid] for sid in collections[idx]]
        loads = group(panels[idx], "load_size")
        if joint_load:
            if joint_load in loads:
                parents = members[:joint_load]
                if reader.method == "ga":
                    parents = [source(f"qasper/collection{idx}/{joint_load}", "\n\n".join(d["text"] for d in parents))]
                state = reader.state(parents)
                if state is not None:
                    reader.read(loads[joint_load], reader.name + "-joint", state)
            continue
        if merge_rules:
            parents = [reader.state([doc]) for doc in members]
            for size, rows in sorted(loads.items()):
                read_merges(reader, rows, parents[:size], merge_rules, cutoffs)
            continue
        independent = []
        sequential = None
        stream_ready = True
        for count, doc in enumerate(members, start=1):
            if reader.method != "base":
                single = reader.state([doc])
                independent.append(single)
                if stream_ready:
                    sequential = single if count == 1 else reader.state([doc], sequential)
                    stream_ready = sequential is not None
            if arrivals_only:
                current = [r for r in loads[max(loads)] if r["arrival"] == count-1]
                if reader.method == "base":
                    # Existing ICL reads cover the scheduled loads. Fill only the
                    # missing arrival checkpoint for questions from the final panel.
                    if count not in loads and current:
                        content = "\n\n".join(paper["text"] for paper in members[:count])
                        reader.read(current, "ICL-immediate", evidence=content)
                elif stream_ready and sequential is not None:
                    reader.read(current, reader.name + "-immediate", sequential)
                continue
            if count not in loads:
                continue
            rows = loads[count]
            content = "\n\n".join(r["text"] for r in members[:count])
            if reader.method == "base":
                reader.read(rows, "Base")
                reader.read(rows, "ICL", evidence=content)
                continue
            if stream_ready:
                reader.read(rows, reader.name + "-sequential", sequential)
            if not skip_joint:
                joined = source(f"qasper/collection{idx}/{count}", content)
                joint = reader.state([joined] if reader.method == "ga" else members[:count])
                if joint is not None:
                    reader.read(rows, reader.name + "-joint", joint)
            for candidate, doc in zip(independent, members[:count]):
                if candidate is None:
                    continue
                state = reader.state([doc]) if reader.method != "ga" else candidate
                reader.read([r for r in rows if r["source_id"] == doc["source_id"]], reader.name + "-independent", state)
            if all(independent):
                with mean_state(reader, independent) as active:
                    reader.read(rows, reader.name + "-mean", active)


def musique(reader, sources, rows, *, merge_rules=()):
    if reader.method == "base":
        for _, grouped in sorted(group(rows, "source_id").items()):
            reader.read(grouped, "Base+evidence", evidence=grouped[0]["evidence"])
        return
    cutoffs = {}
    for sid, grouped in sorted(group(rows, "source_id").items()):
        a, b = (sources[sid + "/" + suffix] for suffix in ("A", "B"))
        if merge_rules:
            read_merges(reader, grouped, [reader.state([a]), reader.state([b])],
                        merge_rules, cutoffs, grouped[0]["evidence"])
            continue
        states = []
        for label, current in (("A", a), ("B", b)):
            state = reader.state([current])
            states.append(state)
            if state is not None:
                reader.read(grouped, reader.name + "-" + label, state)
        if all(states):
            with mean_state(reader, states) as active:
                reader.read(grouped, reader.name + "-mean", active)
                reader.read(grouped, reader.name + "-mean+evidence", active, grouped[0]["evidence"])
            first = reader.state([a]) if reader.method != "ga" else states[0]
            active = reader.state([b], first)
            if active is not None:
                reader.read(grouped, reader.name + "-sequential", active)


def derived(reader, phase, sources, rows):
    if phase == "revision":
        for sid, pairs in sorted(group(rows, "pair").items()):
            initial, latest = (sources[key] for key in (sid + "/dated", sid + "/revised/dated"))
            by_version = group(pairs, "version")
            if reader.method == "base":
                reader.read(by_version["revised"], "Base")
                for label, order in (("forward", (initial, latest)), ("reverse", (latest, initial))):
                    reader.read(by_version["revised"], "ICL-" + label,
                                evidence="\n\n".join(doc["text"] for doc in order))
                continue
            for label, order in (("forward", (initial, latest)), ("reverse", (latest, initial))):
                first = reader.state([order[0]])
                if first is None:
                    continue
                version = "original" if label == "forward" else "revised"
                reader.read(by_version[version], reader.name + "-independent-" + version, first)
                last = reader.state([order[1]], first)
                if last is not None:
                    reader.read(by_version["revised"], reader.name + "-" + label, last)
        return
    for sid, items in sorted(group(rows, "source_id").items()):
        doc = sources[sid]
        if reader.method == "base":
            reader.read(items, "Base")
            reader.read(items, "ICL", evidence=doc["text"])
        else:
            state = reader.state([doc])
            if state is not None:
                reader.read(items, reader.name, state)


if __name__ == "__main__":
    freeze_qasper()
