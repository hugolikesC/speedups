"""Enroll, check, record and replay the bounded finite-state study."""
import argparse
from collections import Counter
import gc
import os
from pathlib import Path
import platform
from random import Random
import re
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kernels as k
import native
import protocol as p
from protocol import METHODS, MODES, SEEDS, need

HASH_SEED = "280173"


def orders(key, mode):
    rng = Random(int(p.digest(f"{key}/{mode}".encode())[:16], 16))
    rows = [[METHODS[(i+j) % 6] for j in (0, 1, 5, 2, 4, 3)] for i in range(6)]
    rng.shuffle(rows)
    return [list(METHODS), *rows]


def fresh(table, histories):
    """Fresh payload hashes, preserving any byte aliases within this call."""
    copied = {}

    def clone(x):
        if id(x) not in copied:
            copied[id(x)] = memoryview(x).tobytes()
        return copied[id(x)]

    return tuple(map(clone, table)), tuple((s, clone(events)) for s, events in histories)


def bind(c, mod, method, label, table, histories):
    if method == "Hand":
        return lambda token: mod.special(label, table, histories)
    if method == "Python":
        return lambda token: k.forward(table, histories)
    if method == "Bytes":
        return lambda token: k.translated(table, histories)
    native_fn = getattr(c, method.lower())
    return lambda token: native_fn(token)


def invoke(c, mod, method, mode, label, original, histories, timing):
    table, series = fresh(original, histories)
    call = bind(c, mod, method, label, table, series)
    checked = mode == "checked"
    if not checked:
        token = c.validate(table, series)
    if timing:
        gc.collect(0)
        start = perf_counter_ns()
    if checked:
        token = c.validate(table, series)
    got = call(token)
    if checked:
        del token
    elapsed = perf_counter_ns() - start if timing else None
    need((table, series) == (original, histories), "input changed")
    return elapsed, got


def run(c, mod, key, mode, label, table, histories, expected, timing):
    replies = []
    schedule = orders(key, mode)
    clocks = {m: [] for m in METHODS}
    if timing:
        gc.collect()
    for i, order in enumerate(schedule if timing else schedule[:1]):
        for method in order:
            ns, got = invoke(c, mod, method, mode, label, table, histories, timing)
            k.verify(got, expected)
            replies.append(got)
            if i:
                need(ns > 0, "insufficient timer resolution")
                clocks[method].append(ns)
    for got in replies:
        k.verify(got, expected)
    return dict(order=schedule, ns=clocks)


def cases(c, base, eligibility):
    for code in p.CODES:
        slot = eligibility["slots"][code]
        if slot["status"] != "eligible":
            continue
        mod = p.module(base, code, slot["sha256"])
        for seed in SEEDS:
            label, table, histories, token = p.sample(c, mod, seed)
            stamp = p.identity(table, histories)
            key = f"{code}/{seed}"
            need(label == slot["label"] and stamp == slot["inputs"][str(seed)],
                 (key, "input differs from preflight"))
            expected = k.reference(table, histories)
            resets = sum(row.count(row[0]) == len(row) for row in table)
            info = dict(input=stamp, output=p.digest(bytes(expected)), states=len(table[0]),
                        alphabet=len(table), resets=resets, histories=len(histories),
                        events=sum(len(stream) for _, stream in histories))
            yield key, mod, label, table, histories, token, expected, info


def identity(frozen, eligibility):
    return dict(format="convergence-timing-v1", frozen=p.fingerprint(frozen),
                eligibility=p.fingerprint(eligibility), register=eligibility["slots"])


def boundary_order(key):
    return MODES if int(p.digest(key.encode())[-1], 16) % 2 else MODES[::-1]


def record(c, base, frozen, eligibility, runtime):
    p.enrolled(base, frozen, eligibility)
    rows = {}
    for key, mod, label, table, histories, token, expected, info in cases(c, base, eligibility):
        print(key, file=sys.stderr, flush=True)
        row = rows[key] = dict(info=info)
        for mode in boundary_order(key):
            row[mode] = run(c, mod, key, mode, label, table, histories, expected, True)
        row["work"] = k.counts(c, token, table, histories, expected)
    p.unchanged(base, frozen)
    return dict(study=identity(frozen, eligibility), runtime=runtime, cases=rows)


def verify(data, c, base, frozen, eligibility, replay=False):
    p.enrolled(base, frozen, eligibility)
    need(set(data) == {"study", "runtime", "cases"}
         and p.wire(data["study"]) == p.wire(identity(frozen, eligibility)), "study identity")
    env = data["runtime"]
    need(set(env) == {"python", "os", "machine", "hash_seed"} and env["hash_seed"] == HASH_SEED
         and all(re.fullmatch(r"[A-Za-z0-9_.-]+", x) for x in env.values())
         and re.fullmatch(r"3\.(13|15)\.\d+", env["python"]), "runtime")
    seen = set()
    for key, mod, label, table, histories, token, expected, info in cases(c, base, eligibility):
        row = data["cases"][key]
        need(key not in seen and set(row) == {"info", "work", *MODES}
             and p.wire(row["info"]) == p.wire(info), (key, "case"))
        seen.add(key)
        work = k.counts(c, token, table, histories, expected)
        need(p.wire(row["work"]) == p.wire(work), (key, "work counters"))
        for mode in MODES:
            observed = row[mode]
            need(set(observed) == {"order", "ns"} and observed["order"] == orders(key, mode)
                 and set(observed["ns"]) == set(METHODS), (key, mode, "schedule"))
            for method, times in observed["ns"].items():
                need(type(times) is list and len(times) == 6
                     and all(type(t) is int and t > 0 for t in times), (key, mode, method))
            if replay:
                run(c, mod, key, mode, label, table, histories, expected, False)
    need(set(data["cases"]) == seen, "unregistered cases")
    p.unchanged(base, frozen)


def runtime():
    need(os.getenv("PYTHONHASHSEED") == HASH_SEED and not sys.flags.ignore_environment and
         sys.version_info[:2] in ((3, 13), (3, 15)) and gc.isenabled(),
         f"run ordinary CPython 3.13 or 3.15 with PYTHONHASHSEED={HASH_SEED}, without -I or -E")
    return dict(python=platform.python_version(), os=platform.system(),
                machine=platform.machine(), hash_seed=HASH_SEED)


def enrollments():
    return p.read(HERE / "sources.json"), p.read(HERE / "eligibility.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    for flag in ("freeze", "check", "audit", "measure"):
        action.add_argument("--" + flag, action="store_true")
    for flag in ("verify", "replay"):
        action.add_argument("--" + flag, nargs="+", type=Path)
    parser.add_argument("--held-directory", type=Path, default=HERE)
    parser.add_argument("--failures", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    base = args.held_directory.resolve()
    if (not __debug__ or args.measure != bool(args.out) or (args.failures and not args.freeze)
            or (args.out and args.out.exists())):
        parser.error("enable checks, pair --measure with a new --out and use --failures only at freeze")
    if args.freeze:
        need(base.is_dir(), "expected a workload directory")
        frozen = p.freeze(base, p.load(args.failures) if args.failures else {})
        p.save(HERE / "sources.json", frozen)
        print("Frozen", p.fingerprint(frozen), Counter(v["status"] for v in frozen["slots"].values()))
        return
    with native.compiled() as c:
        if args.audit:
            import check
            check.exercise(c)
            print("Standalone native checks passed.")
        elif args.check:
            results = p.preflight(c, base, p.read(HERE / "sources.json"))
            p.save(HERE / "eligibility.json", results)
            print("Checked", p.fingerprint(results), Counter(v["status"] for v in results["slots"].values()))
            for code, row in results["slots"].items():
                if row["status"] != "eligible":
                    print(code, row["status"], row["reason"])
        else:
            frozen, eligibility = enrollments()
            if args.measure:
                data = record(c, base, frozen, eligibility, runtime())
                verify(data, c, base, frozen, eligibility)
                p.save(args.out, data)
                print(args.out.name, p.fingerprint(data))
            else:
                if args.replay:
                    need(p.wire(p.preflight(c, base, frozen)) == p.wire(eligibility),
                         "preflight status changed")
                for file in args.verify or args.replay:
                    verify(p.read(file), c, base, frozen, eligibility, bool(args.replay))
                    print("Replayed" if args.replay else "Verified", file.name)


if __name__ == "__main__":
    main()
