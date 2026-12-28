"""Repeat the fixed splice comparison in six isolated, order-paired interpreters."""

import argparse
from functools import partial
import gc
from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
import trial as original
from trial import e, t

SCHEMA = "splice-pairs-v1"
METHODS = ("Whole", "Blocks", "H", "Control")
STAGES = ("test", "project")
N = 6
PERMUTATIONS = tuple(permutations(range(4)))
PINS = {
    "repeat/PLAN.md": "d2560cd24e3282b83ddb8d8a1f83904eddec0324af4ec11f58fd5df593a9368e",
    "sources.json": "25df45056f66d08088ff344c61a60e0f2636aacda867afeef47a03083e972f0b",
    "choice.json": "8f20384d8fe12d0bc654324710b1458607039d38eb7f8d15c373cbf828f5bb64",
    "development-313.json": "d3c97a4b59f39de736734e5108e74a757c33e80ac6fdb0b76536251c2ae4fbef",
    "test-313.json": "1bc8b3a02c06d2fb8e9ddcbd9995e5a0efe908a06ac7a32c2faa428be5b73b7e",
    "test-315.json": "45b5d8cf06ea9ece41b22464c8a27e1fedcfa940100708cf2a66cafcd085d2a7",
    "project-313.json": "4801c3bc7c3923a401d7b50824252b831b67fc18da60a42f54c764c0c481b8a9",
    "project-315.json": "0c17ad0d2a76b13330aadb0890adfc64a77f86967d6a029ad7e6a110ed956b2e",
}


def same(a, b, where):
    t.need(t.wire(a) == t.wire(b), where)


def official(stage, version, choice):
    data = t.read(BASE / f"{stage}-{version}.json")
    record = e.unseal(data)
    e.check_platform(record["runtime"])
    t.need(record["stage"] == stage and record["runtime"]["python"].startswith(
        "3.13." if version == "313" else "3.15."), "prior split or version")
    same(record["choice"], choice, "original choice")
    t.need(record["sources"] == {**original.sources(), **original.extras(stage)}, "source pins")
    out = {}
    for key, case in record["cases"].items():
        e.check_times(key, case, original.METHODS)
        work = case["work"]
        info = case["detail"]
        t.need(set(work) == set(original.METHODS) and
               all(w["replies"] == info["edits"] + 1 for w in work.values())
               and work["Whole"]["scanned_bytes"] == info["whole_rescan_bytes"], key + " work")
        out[key] = {k: case[k] for k in ("input", "output", "detail", "work")}
    t.need(len(out) == {"development": 12, "test": 22, "project": 2}[stage], "case count")
    return out


def protocol():
    """Check the immutable originals without loading competing general editors."""
    t.need(e.pins(BASE, PINS) == PINS, "original file or plan changed")
    official("development", "313", None)
    pick = original.fixed("test")  # Recomputes the exact product over development medians.
    t.need(pick["method"] == "H" and pick["sha256"] == original.sources()["H/engine.py"],
           "expected the published H selection")
    groups = {}
    for stage in STAGES:
        cases = official(stage, "313", pick)
        same(cases, official(stage, "315", pick), stage + " evidence across interpreters")
        for row in cases.values():
            row["work"] = {k: row["work"][k] for k in METHODS}
        groups[stage] = cases
    return dict(pins=PINS, sources=e.pins(HERE, ("paired.py", "tables.py", "check.py")),
                choice=pick, seeds=list(original.SEEDS["test"]), groups=groups)


def streams():
    for stage in STAGES:
        for key, sample, special in original.streams(stage):
            makers = dict(Whole=original.controls.Whole, Blocks=original.controls.Blocks,
                          H=t.module(BASE, "H/engine.py").make, Control=special)
            yield stage, key, sample, makers


def flat(meta):
    return {stage + "/" + k: v for stage in STAGES for k, v in meta["groups"][stage].items()}


def bind(sample, makers):
    initial, scan, merge, _ = sample
    return {k: partial(fn, initial, scan, merge) for k, fn in makers.items()}


def references(meta, replay=False):
    """Generate canonical answers and recompute callback work once outside the workers."""
    answers = {}
    for stage, name, sample, makers in streams():
        key = stage + "/" + name
        t.need(key not in answers, key)
        initial, _, _, edits = sample
        expected = (original.project_reference(sample) if stage == "project"
                    else original.validator.validate(sample))
        observed = dict(detail=original.analysis.describe(sample), input=e.inputs(initial, edits),
                        output=e.answers(expected, original.encode),
                        work={k: original.analysis.account(m, sample) for k, m in makers.items()})
        same(observed, meta["groups"][stage][name], key + " regenerated evidence")
        if replay:
            e.exercise(key, bind(sample, makers), edits, expected, original.encode, clock=False)
        t.need(e.inputs(initial, edits) == observed["input"], key + " mutated inputs")
        answers[key] = [original.encode(v).decode("ascii") for v in expected]
    t.need(answers.keys() == flat(meta).keys(), "regenerated inventory")
    return answers


def sequence(meta, index):
    """Three permutations of whole groups and their streams, each paired with its reversal."""
    pair = index // 2
    keys = []
    for stage in STAGES[::-1] if pair % 2 else STAGES:
        names = meta["groups"][stage]
        keys.extend(stage + "/" + name for name in sorted(
            names, key=lambda k: t.digest(f"{pair}/{stage}/{k}".encode("ascii"))))
    return keys[::-1] if index % 2 else keys


def orders(rank, index):
    # Distribute all 24 row permutations over 24 streams. Each stream gets
    # six distinct permutations. Warmup is separate from the Williams square.
    warm = PERMUTATIONS[(rank + 7 * index + 11) % 24]
    rows = PERMUTATIONS[(rank + 5 * index) % 24]
    return [[METHODS[j] for j in warm],
            *[[METHODS[(i + d) % 4] for d in (0, 1, 3, 2)] for i in rows]]


def run_one(key, order, sample, makers, stamps):
    factories = bind(sample, makers)
    raw, warm = {m: [] for m in METHODS}, {}
    gc.collect()
    for index, row in enumerate(order):
        for name in row:
            pair, held = e.timed(factories[name], sample[3])
            e.compare(held, stamps, original.encode, (key, name, index))
            del held
            if index:
                raw[name].append(list(pair))
            else:
                warm[name] = list(pair)
    return dict(order=order, ns=raw, warmup_ns=warm)


def worker(index, payload):
    runtime = e.platform_info()
    meta = protocol()
    identity = t.fingerprint(meta)
    t.need(identity == payload["identity"], "worker sources differ")
    info = flat(meta)
    rank = {k: j for j, k in enumerate(sorted(info))}
    samples = {s + "/" + k: (sample, makers) for s, k, sample, makers in streams()}
    t.need(samples.keys() == payload["answers"].keys() == info.keys(), "worker cases")
    seq = sequence(meta, index)
    rows = {}
    for key in seq:
        sample, makers = samples[key]
        stamps = [s.encode("ascii") for s in payload["answers"][key]]
        answer = e.answers(stamps, bytes)
        source = e.inputs(sample[0], sample[3])
        t.need((source, answer) == (info[key]["input"], info[key]["output"]), key + " digests")
        row = run_one(key, orders(rank[key], index), sample, makers, stamps)
        t.need(e.inputs(sample[0], sample[3]) == source, key + " changed input")
        rows[key] = dict(input=source, output=answer, **row)
    return dict(index=index, runtime=runtime, identity=identity, sequence=seq, cases=rows)


def check_worker(item, index, runtime, meta):
    seq = sequence(meta, index)
    fields = {"index", "runtime", "identity", "sequence", "cases"}
    t.need(type(item) is dict and set(item) == fields and type(item["index"]) is int
           and item["index"] == index and item["sequence"] == seq and item["runtime"] == runtime
           and item["identity"] == t.fingerprint(meta), "worker identity or sequence")
    info = flat(meta)
    rows = item["cases"]
    t.need(type(rows) is dict and rows.keys() == info.keys(), "worker streams")
    for rank, key in enumerate(sorted(info)):
        row = rows[key]
        t.need(type(row) is dict and set(row) == {"input", "output", "order", "ns", "warmup_ns"}
               and row["order"] == orders(rank, index) and row["input"] == info[key]["input"]
               and row["output"] == info[key]["output"], key + " schedule or digests")
        raw, warm = row["ns"], row["warmup_ns"]
        t.need(type(raw) is type(warm) is dict and set(raw) == set(warm) == set(METHODS), key)
        for method, pairs in raw.items():
            t.need(type(pairs) is list and len(pairs) == 4, key + " pass count")
            for pair in [warm[method], *pairs]:
                t.need(type(pair) is list and len(pair) == 2 and all(type(t) is int for t in pair)
                       and 0 < pair[1] <= pair[0], (key, method, "clocks"))


def check_runtime(runtime):
    e.check_platform(runtime)
    t.need(runtime["python"].startswith(("3.13.", "3.15.")), "use CPython 3.13 or 3.15")


def measure():
    runtime = e.platform_info()
    check_runtime(runtime)
    meta = protocol()
    payload = t.wire(dict(identity=t.fingerprint(meta), answers=references(meta)))
    workers = []
    for index in range(N):
        print(f"Fresh worker {index+1}/{N}", file=sys.stderr, flush=True)
        cmd = [sys.executable, "-B", "-S", str(HERE / "paired.py"), "--worker", str(index)]
        item = json.loads(subprocess.check_output(cmd, input=payload), object_pairs_hook=t.distinct)
        check_worker(item, index, runtime, meta)
        workers.append(item)
    same(meta, protocol(), "sources changed during collection")
    return e.seal(dict(schema=SCHEMA, runtime=runtime, protocol=meta, workers=workers))


def verify(data, replay=False):
    rec = e.unseal(data)
    t.need(type(rec) is dict and set(rec) == {"schema", "runtime", "protocol", "workers"}
           and rec["schema"] == SCHEMA, "record fields")
    check_runtime(rec["runtime"])
    meta = protocol()
    same(rec["protocol"], meta, "changed sources, work or reference digests")
    workers = rec["workers"]
    t.need(type(workers) is list and len(workers) == N, "worker count")
    for i, item in enumerate(workers):
        check_worker(item, i, rec["runtime"], meta)
    if replay:
        references(meta, replay=True)
    return rec


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cmd = parser.add_mutually_exclusive_group(required=True)
    cmd.add_argument("--measure", action="store_true")
    cmd.add_argument("--verify", type=Path, metavar="FILE")
    cmd.add_argument("--replay", type=Path, metavar="FILE")
    cmd.add_argument("--worker", type=int, choices=range(N), help=argparse.SUPPRESS)
    parser.add_argument("--out", type=Path, metavar="NEW.json")
    args = parser.parse_args()
    if not __debug__ or args.measure != bool(args.out):
        parser.error("enable checks and supply --out only for --measure")
    if args.out and (args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir()):
        parser.error("choose a new file in an existing directory")
    try:
        if args.worker is not None:
            payload = json.load(sys.stdin, object_pairs_hook=t.distinct)
            print(t.wire(worker(args.worker, payload)).decode("ascii"))
        elif args.measure:
            t.save(args.out, measure())
        else:
            verify(t.read(args.verify or args.replay), bool(args.replay))
            print("Verified six paired workers and both stream groups.")
    except (OSError, KeyError, ValueError, TypeError, IndexError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
