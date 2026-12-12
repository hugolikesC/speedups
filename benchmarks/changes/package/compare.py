"""Cold, complete streams through the public TrackedMap and four controls."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from random import Random
import sys

from scores import CONTROLS, CUMULATIVE, LIMITS, METHODS, summarize


HERE = Path(__file__).resolve().parent
PINNED = (
    "speedups/tracked.py", "speedups/__init__.py", "benchmarks/balance.py",
    "benchmarks/changes/PLAN.md", "benchmarks/changes/check.py",
    "benchmarks/changes/controls.py", "benchmarks/changes/measure.py",
)
STAGES = ("streams", "source")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def sources(repo):
    files = {k: digest(repo / k) for k in PINNED}
    files.update({k: digest(HERE / k) for k in ("compare.py", "scores.py")})
    return files


def observations_hash(data):
    raw = {k: v for k, v in data.items() if k not in ("summary", "observations_sha256")}
    return sha256(json.dumps(raw, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


def setup(repo):
    pins = json.loads((HERE / "frozen.json").read_bytes())
    require(sources(repo) == pins, "package, adapter or protocol digest mismatch")
    changes = repo / "benchmarks" / "changes"
    sys.path[:0] = [str(changes), str(repo)]
    import measure
    import speedups
    from speedups import TrackedMap
    from speedups import tracked

    for module, path in (("measure", changes / "measure.py"), ("check", changes / "check.py"),
                         ("controls", changes / "controls.py"),
                         ("balance", changes.parent / "balance.py")):
        require(Path(sys.modules[module].__file__).resolve() == path, "protocol location")
    require(Path(speedups.__file__).resolve() == repo / "speedups" / "__init__.py"
            and Path(tracked.__file__).resolve() == repo / "speedups" / "tracked.py"
            and TrackedMap is tracked.TrackedMap, "wrong package import")
    require(tuple(measure.CONTROLS) == CONTROLS, "control roster")

    def default(fn, initial, frames):
        return TrackedMap(fn, initial).stream(frames)

    def bounded(fn, initial, frames):
        return TrackedMap(fn, initial, max_entries=64, max_edges=256).stream(frames)

    return measure, TrackedMap, {**measure.CONTROLS, "tracked": default, "bounded": bounded}, pins


def synthetic():
    def choose(request, read):
        if request == "constant":
            return False
        field = read("which")
        if field is None:
            return read(request)
        read("which")
        return read(field)

    ids = ["a", "b", "a", "constant"]
    yield "s-branches", choose, {"a": 0}, [
        (d, ids.copy()) for d in ({}, {"irrelevant": 7}, {"which": "a"},
                                  {"a": b"1"}, {"a": "1"}, {"a": None}, {"which": None})]

    def many(request, read):
        if request == "wide":
            return sum(read(str(i)) or 0 for i in range(257))
        return read(request)

    fields = [str(i) for i in range(80)]
    yield "s-limits", many, {k: int(k) for k in fields}, [
        ({}, fields + ["wide", "wide"]), ({"5": -5}, []),
        ({}, fields[::-1] + ["wide"]), ({"0": None}, ["0", "79", "wide"])]


def workload_digests(protocol, stage):
    if stage == "smoke":
        return {}
    # This check belongs exclusively to real, unsealed stages.
    pinned = protocol.source_map(stage)
    return {k + "/cases.py": pinned[k + "/cases.py"] for k in protocol.SECTIONS[stage]}


def cases(protocol, stage, seed):
    if stage == "smoke":
        yield from synthetic()
        return
    for family in protocol.SECTIONS[stage]:
        group = list(protocol.load(family + "/cases.py").cases(seed))
        require(len(group) == 2, "two streams per family")
        yield from group


def answer_hash(rows):
    """Type-tag and length-frame every primitive answer, including raw bytes."""
    h = sha256()
    for row in rows:
        h.update(f"{len(row)};".encode())
        for value in row:
            if type(value) is bytes:
                raw = value
            elif type(value) is str:
                raw = value.encode("utf-8", "surrogatepass")
            elif type(value) is int:
                raw = hex(value).encode()
            else:
                raw = repr(value).encode()
            h.update(f"{type(value).__name__}:{len(raw)}:".encode())
            h.update(raw)
    return h.hexdigest()


def untimed(env, case, work=None):
    """Use separate instances to collect stats after the whole stream."""
    protocol, mapper, methods, _ = env
    name, fn, initial, frames = case
    protocol.input_ok(initial, frames)
    snapshot = initial.copy(), [(d.copy(), ids.copy()) for d, ids in frames]
    truth = protocol.expected(fn, initial, frames)
    if work is None:
        work = {k: list(protocol.inspect_run(run, fn, initial, frames, truth))
                for k, run in methods.items()}
    stats = {}
    for k, (entries, edges) in LIMITS.items():
        obj = (mapper(fn, initial) if k == "tracked" else
               mapper(fn, initial, max_entries=entries, max_edges=edges))
        out = list(obj.stream(iter(frames)))
        require(len(out) == len(truth) and all(protocol.same(x, y) for x, y in zip(out, truth)),
                f"{k} stats run returned wrong values")
        stats[k] = dict(obj.stats._asdict())
    require(snapshot == (initial, frames), "stats pass mutated input")
    return dict(name=name, frames=len(frames), outputs=sum(map(len, truth)),
                answer_sha256=answer_hash(truth), work=work, stats=stats)


def check_record(protocol, r, rng):
    require(type(r["frames"]) is int and r["frames"] > 0, "bad frame count")
    n = r["outputs"]
    require(type(n) is int and n >= 0, "bad output count")
    value = r["answer_sha256"]
    require(type(value) is str and len(value) == 64 and
            all(c in "0123456789abcdef" for c in value), "bad answer digest")
    work = r["work"]
    require(set(work) == set(METHODS) and work["direct"][0] == n, "method counts")
    for k, (calls, reads) in work.items():
        require(type(calls) is type(reads) is int and 0 <= calls <= n
                and 0 <= reads <= work["direct"][1], "invalid work counts")
    require(set(r["stats"]) == set(LIMITS), "package stats")
    for k, (entries, edges) in LIMITS.items():
        s = r["stats"][k]
        require(set(s) == {*CUMULATIVE, "entries", "edges"}
                and all(type(v) is int and v >= 0 for v in s.values()), "bad counters")
        require(s["evaluations"] == work[k][0] == n - s["hits"], "evaluation identity")
        require(s["entries"] == s["evaluations"] - s["uncached"]
                - s["evictions"] - s["invalidations"], "entry accounting")
        require(s["entries"] <= entries and s["edges"] <= min(edges, work[k][1])
                and (s["entries"] or not s["edges"]), "capacity")
        require(work[k][0] >= work["indexed"][0] and work[k][1] >= work["indexed"][1],
                "bounded cache skipped an indexed miss")
    expected = [order for timed, order in protocol.blocked_orders(METHODS, rng) if timed]
    actual = [row["order"] for row in r["rounds"]]
    require(len(actual) == 2*len(METHODS) and actual == expected, "round schedule")
    protocol.check_balance(actual, METHODS)
    for row in r["rounds"]:
        require(set(row["ns"]) == set(METHODS)
                and all(type(t) is int and t > 0 for t in row["ns"].values()), "nanoseconds")


def verify(env, data, replay=False):
    protocol, _, _, pins = env
    stage, seed = data["stage"], data["seed"]
    require(stage in (*STAGES, "smoke") and type(seed) is int and seed in protocol.SEEDS,
            "stage or seed")
    require(data["observations_sha256"] == observations_hash(data), "observations digest")
    require(all(type(data[k]) is str and data[k] for k in ("python", "implementation", "machine", "os")),
            "environment metadata")
    require(stage == "smoke" or data["hash_seed"] == protocol.HASH_SEED, "hash seed")
    require(data["methods"] == list(METHODS) and data["limits"] ==
            {k: list(v) for k, v in LIMITS.items()}, "method roster")
    require(data["sources"] == pins and data["workloads"] == workload_digests(protocol, stage),
            "source roster")
    rows = data["cases"]
    families = "S" if stage == "smoke" else protocol.SECTIONS[stage]
    require(len(rows) == 2*len(families) == len({r["name"] for r in rows}), "case roster")
    rng = Random(seed)
    for i, r in enumerate(rows):
        require(r["name"].startswith(families[i//2].lower()+"-"), "case family")
        check_record(protocol, r, rng)
    require(data["summary"] == summarize([data]), "summary mismatch")
    if replay:
        require(data["python"] == platform.python_version()
                and data["implementation"] == platform.python_implementation(),
                "replay on the recorded Python")
        require(data["hash_seed"] == os.environ.get("PYTHONHASHSEED"), "replay hash seed")
        for r, case in zip(rows, cases(protocol, stage, seed), strict=True):
            require({k: v for k, v in r.items() if k != "rounds"} == untimed(env, case),
                    "untimed replay mismatch")


def measure(env, stage, repeat):
    protocol, _, methods, pins = env
    seed = protocol.SEEDS[int(repeat)]
    hash_seed = os.environ.get("PYTHONHASHSEED")
    require(stage == "smoke" or (hash_seed == protocol.HASH_SEED and not sys.flags.ignore_environment),
            "set PYTHONHASHSEED=280173")
    workloads = workload_digests(protocol, stage)
    rng, rows = Random(seed), []
    for case in cases(protocol, stage, seed):
        print(case[0], file=sys.stderr, flush=True)
        result = protocol.one(case, methods, rng)
        row = untimed(env, case, result["work"])
        row["rounds"] = result["rounds"]
        rows.append(row)
    data = dict(stage=stage, seed=seed, hash_seed=hash_seed, python=platform.python_version(),
                machine=platform.machine(), os=platform.system(), sources=pins, workloads=workloads,
                implementation=platform.python_implementation(),
                methods=list(methods), limits={k: list(v) for k, v in LIMITS.items()}, cases=rows)
    data["observations_sha256"] = observations_hash(data)
    data["summary"] = summarize([data])
    verify(env, data)
    return data


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--repo", type=Path, default=HERE.parents[2], help="repository root")
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--stage", choices=STAGES)
    mode.add_argument("--smoke", action="store_true")
    mode.add_argument("--verify", type=Path, nargs="+")
    cli.add_argument("--repeat", action="store_true", help="use second seed")
    cli.add_argument("--replay", action="store_true", help="recheck answers and work when verifying")
    args = cli.parse_args()
    env = setup(args.repo.resolve())
    if args.verify:
        runs = [json.loads(p.read_bytes()) for p in args.verify]
        for data in runs:
            verify(env, data, args.replay)
        for field in ("stage", "python", "implementation", "machine", "os", "hash_seed"):
            require(len({r[field] for r in runs}) == 1, "mixed " + field)
        require(len({r["seed"] for r in runs}) == len(runs), "duplicate seed")
        result = summarize(sorted(runs, key=lambda d: d["seed"]))
    else:
        require(not args.replay, "--replay requires --verify")
        result = measure(env, "smoke" if args.smoke else args.stage, args.repeat)
    print(json.dumps(result, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
