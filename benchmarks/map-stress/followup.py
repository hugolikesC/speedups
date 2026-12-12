"""Post-study checks of T on the original stress cases and byte records."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
import runpy
from statistics import median
from time import perf_counter_ns

from bench import rotation
from runners import METHODS, PUBLIC, reference, validate
from workloads import Case, cases

T_PATH = Path(__file__).resolve().parents[1] / "confirmation" / "T" / "candidate.py"
T_HASH = "e3cbd7d7f33792fa4e792d319e3d426b438dc505758b66712d748e8ec0eead6d"


def digest(record):
    return sha256(record).digest() if record[0] else None


def record(size, valid, serial):
    return bytes([valid]) + serial.to_bytes(4, "little") + bytes(size - 5)


def endpoints(exposed):
    rows = [record(4096, True, 0) if i < 25 or i in (73, 120)
            else record(131072, False, i) for i in range(121)]
    if exposed:
        for j in (73, 120):
            rows[j-1], rows[j] = rows[j], rows[j-1]
    return rows


def additions():
    yield Case("valid_period", digest, lambda: [record(32768, True, i % 8) for i in range(384)])
    yield Case("valid_first", digest, lambda: [record(32768, i == 0, i) for i in range(384)])
    yield Case("valid_last", digest, lambda: [record(32768, i == 0, i) for i in reversed(range(384))])
    yield Case("hidden_width", digest, lambda: endpoints(False))
    yield Case("visible_width", digest, lambda: endpoints(True))


def load_methods():
    if sha256(T_PATH.read_bytes()).hexdigest() != T_HASH:
        raise ValueError("T differs from the source tested in this report")
    fixed = runpy.run_path(str(PUBLIC.parent / "confirmation" / "R" / "controls.py"))
    return {"tight": fixed["tight"], "map": METHODS["map"], "bulk": fixed["bulk"],
            "T": runpy.run_path(str(T_PATH))["run"], "E": METHODS["E"], "F": METHODS["F"]}


def check(methods, work):
    audit = runpy.run_path(str(PUBLIC / "S" / "check.py"))["audit"]
    report = audit(methods["T"])
    follow = list(additions())
    for left, right in [(1, 2), (3, 4)]:
        if sorted(follow[left].make()) != sorted(follow[right].make()):
            raise AssertionError("Unmatched byte records")
    observed = {}
    for case in work:
        expected, distinct = reference(case)
        items = case.make()
        calls = []

        def tracked(x):
            calls.append(x)
            return case.fn(x)

        out, count = methods["T"](tracked, items, case.key)
        validate("T", out, count, expected, distinct)
        seen = set()
        pos = 0
        for x in items:
            k = x if case.key is None else case.key(x)
            if pos < len(calls) and calls[pos] is x:
                pos += 1
            elif k not in seen:
                raise AssertionError("Skipped first representative")
            seen.add(k)
        if pos != count or pos != len(calls):
            raise AssertionError("Wrong call count or order")
        observed[case.name] = count
    return dict(contract=report, observed=observed)


def measure(case, methods, rng, cycles):
    expected, distinct = reference(case)
    info = {m: dict(ns=[], calls=[]) for m in methods}
    alias = dict(zip(METHODS, methods))
    warmup = [rng.sample(list(methods), len(methods)) for _ in range(2)]
    order = [[alias[name] for name in row] for _ in range(cycles) for row in rotation(rng)]
    for i, row in enumerate(warmup + order):
        for name in row:
            run, items = methods[name], case.make()
            start = perf_counter_ns()
            out, count = run(case.fn, items, case.key)
            ns = perf_counter_ns() - start
            validate({"tight": "comp", "bulk": "once"}.get(name, name), out, count, expected, distinct)
            if i >= len(warmup):
                info[name]["ns"].append(ns)
                info[name]["calls"].append(count)
            del out, items
    return dict(n=len(expected), distinct=distinct, methods=info, order=order, warmup=warmup)


def experiment(args):
    methods = load_methods()
    work = [*cases(args.seed), *additions()]
    rng = Random(args.seed)
    data = dict(python=platform.python_version(), runtime=platform.python_implementation(),
                os=platform.system(), machine=platform.machine(), seed=args.seed, T_sha256=T_HASH,
                checks=check(methods, work), cycles=0 if args.check_only else args.cycles)
    if not args.check_only:
        data["cases"] = {c.name: measure(c, methods, rng, args.cycles) for c in work}
    return data


def show(data):
    print("T passed", data["checks"]["contract"]["batches"], "audit batches and",
          len(data["checks"]["observed"]), "workloads")
    if "cases" not in data:
        return
    print("Median milliseconds and median T evaluations")
    print(f"{'case':18}{'tight':>9}{'map':>9}{'bulk':>9}{'T':>9}{'E':>9}{'F':>9}{'calls':>9}")
    for name, case in data["cases"].items():
        stats = case["methods"]
        times = "".join(f"{median(v['ns']) / 1e6:9.3f}" for v in stats.values())
        print(f"{name:18}{times}{median(stats['T']['calls']):9g}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42613)
    parser.add_argument("--cycles", type=int, default=2)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.cycles < 1:
        parser.error("Use at least one cycle")
    result = json.loads(args.report.read_text()) if args.report else experiment(args)
    if args.json:
        print(json.dumps(result, separators=(",", ":"), allow_nan=False))
    else:
        show(result)
