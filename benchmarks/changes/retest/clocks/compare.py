"""Paired clocks for equally bounded caches, plus direct execution."""
import argparse
import json
import os
from pathlib import Path
import platform
from random import Random
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
ROOT = BASE.parents[1]
sys.path[:0] = [str(BASE), str(HERE.parent / "lookahead"), str(HERE.parent / "window"), str(ROOT)]
import measure as p
from measure import require
from lookahead import PanelMap
from short import ShortMap, OneMap
from speedups import TrackedMap
from window import simulate

r = p.load("retest/benchmark.py")
CAPS = (16, 64, 256)
SUITES = {"initial": ("", p.SECTIONS["streams"], p.SEEDS),
          "retest": ("retest/", r.FAMILIES["streams"], r.SEEDS)}
NAMES = ["direct", "lru", "one", "panel", "mru", "tracked"]


def sources(suite):
    prefix, families, _ = SUITES[suite]
    files = ["../../speedups/tracked.py", "../../speedups/__init__.py", "controls.py",
             "../balance.py", "check.py", "measure.py", "tables.py", "retest/benchmark.py",
             "retest/lookahead/lookahead.py", "retest/window/window.py",
             "retest/clocks/compare.py", "retest/clocks/short.py"]
    files += [prefix + x + "/cases.py" for x in families]
    return {name: p.digest(name) for name in files}


def methods(k):
    def adapter(cls, **opts):
        def run(fn, initial, frames):
            return cls(fn, initial, max_entries=k, **opts).stream(frames)
        return run

    return dict(direct=p.CONTROLS["direct"], lru=adapter(ShortMap), one=adapter(OneMap),
                panel=adapter(PanelMap), mru=adapter(PanelMap, policy="mru"),
                tracked=adapter(TrackedMap, max_edges=10**8))


def cases(suite, seed):
    prefix, families, _ = SUITES[suite]
    inputs = p.read(prefix + "inputs.json")
    for x in families:
        path = prefix + x + "/cases.py"
        require(p.digest(path) == inputs[x], "workload changed")
        yield from p.load(path).cases(seed)


def compare_frame(case, k):
    """Compare actual evictions with independent reference policies on every edit."""
    name, fn, initial, frames = case
    caches = [cls(fn, initial, max_entries=k) for cls in (ShortMap, OneMap, PanelMap)]
    options = [(1, 0), (2, 1), (k, None)]
    for (edits, ids), expected in zip(frames, p.expected(fn, initial, frames), strict=True):
        for c in caches:
            c.update(edits)
        initial_state = caches[0].residents
        for cache, (prefix, h) in zip(caches, options):
            require(cache.residents == initial_state, "invalidation mismatch")
            trace = simulate(k, ids, initial=initial_state,
                             choose=(prefix, len(ids) if h is None else h))
            before = cache.evaluations
            require(p.same(cache(ids), expected), "wrong value")
            require(cache.evaluations - before == len(trace.misses), "wrong count")
            require(cache.residents == trace.end == caches[0].residents, "wrong endpoint")


def check():
    for key in ("lru", "one", "panel", "mru", "tracked"):
        run = methods(16)[key]
        p.audit(run)
        r.check_dashboard.audit(run)
    n = 0
    for suite, (_, _, seeds) in SUITES.items():
        for seed in seeds:
            for case in cases(suite, seed):
                for k in CAPS:
                    compare_frame(case, k)
                    n += 1
    print("Verified", n, "ordered streams and the dashboard checks.")


def verify(data):
    stage, seed = data["stage"], data["seed"]
    suite, raw = stage.split("-")
    k = int(raw)
    require(k in CAPS and stage == f"{suite}-{k}", "capacity")
    prefix, families, seeds = SUITES[suite]
    require(seed in seeds and data["sha256"] == r.checksum(data), "seed or digest")
    require(data["methods"] == NAMES and data["hash_seed"] == p.HASH_SEED, "protocol")
    require(data["sources"] == sources(suite), "sources")
    expected = p.read(f"{prefix}streams-315-{seed}.json")["cases"]
    require(len(data["cases"]) == 2 * len(families), "case count")
    rng = Random(seed)
    for c, ref in zip(data["cases"], expected, strict=True):
        require(all(c[key] == ref[key] for key in ("name", "frames", "outputs")), "signature")
        w = c["work"]
        require(set(w) == set(NAMES) and w["direct"] == ref["work"]["direct"], "work")
        require(w["lru"] == w["tracked"], "different LRU work")
        for q, (calls, reads) in w.items():
            require(type(calls) is type(reads) is int and 0 <= calls <= c["outputs"]
                    and reads >= 0, "work counts")
        for q in ("one", "panel"):
            require(all(x <= y for x, y in zip(w[q], w["lru"])), "lost LRU work")
        require(w["panel"][0] <= w["one"][0], "too many panel calls")
        if k == 256:
            require(w["panel"] == w["lru"] == w["one"], "large cache overflow")
        orders = [trial["order"] for trial in c["rounds"]]
        require(orders == [o for timed, o in p.blocked_orders(NAMES, rng) if timed], "order")
        p.check_balance(orders, NAMES)
        for trial in c["rounds"]:
            require(set(trial["ns"]) == set(NAMES) and
                    all(type(v) is int and v > 0 for v in trial["ns"].values()), "duration")


def measure(suite, k, repeat):
    require(os.environ.get("PYTHONHASHSEED") == p.HASH_SEED
            and not sys.flags.ignore_environment, "set PYTHONHASHSEED=280173")
    seed = SUITES[suite][2][int(repeat)]
    rng = Random(seed)
    runners = methods(k)
    pins = sources(suite)
    rows = [p.one(case, runners, rng) for case in cases(suite, seed)]
    data = dict(stage=f"{suite}-{k}", seed=seed, python=platform.python_version(),
                machine=platform.machine(), os=platform.system(), hash_seed=p.HASH_SEED,
                methods=list(runners), sources=pins, cases=rows)
    data["sha256"] = r.checksum(data)
    verify(data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--suite", choices=SUITES)
    group.add_argument("--verify", type=Path)
    parser.add_argument("--capacity", type=int, choices=CAPS, default=16)
    parser.add_argument("--repeat", action="store_true")
    args = parser.parse_args()
    if args.check:
        check()
    elif args.verify:
        verify(json.loads(args.verify.read_bytes()))
        print("Recording verified.")
    else:
        print(json.dumps(measure(args.suite, args.capacity, args.repeat),
                         separators=(",", ":"), allow_nan=False))
