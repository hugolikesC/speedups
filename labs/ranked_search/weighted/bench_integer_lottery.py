"""Full and isolated exact planner comparisons with checked outputs and order."""
from __future__ import annotations

from argparse import ArgumentParser
from dataclasses import asdict, is_dataclass
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
SEED = 491253
GROUPS = {
    "full": ("protect", "protect_fast", "jump_integer", "integer", "compact"),
    "lottery": ("fractions", "scaled"),
    "factor": ("binary", "prefix"),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def schedule(group, rng):
    import balance

    # More blocks for the shorter isolated phases, with fresh balanced
    # shuffles and two warm-ups per block.
    for _ in range(1 if group == "full" else 3):
        yield from balance.blocked_orders(GROUPS[group], rng)


def public_digest(path):
    return sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def fingerprint(value):
    def encode(v):
        if is_dataclass(v):
            return asdict(v)
        if isinstance(v, F):
            return [v.numerator, v.denominator]
        raise TypeError(type(v))
    raw = json.dumps(value, default=encode, sort_keys=True, separators=(",", ":"))
    return sha256(raw.encode("utf-8")).hexdigest()


def instances(archive):
    natural = archive["orders"]["natural"]
    others = [v for k, v in archive["orders"].items() if k != "natural"]
    yield "archive", tuple(archive["costs"]), tuple(map(tuple, [natural, *others])), F(11, 10)
    ids = tuple(range(128))
    yield "ascending", (1,)*128, (ids,), F(11, 10)
    yield "opposed", (1,)*128, (ids, ids[::-1]), F(11, 10)
    rng = Random(SEED)
    for label, n, limit, cap in (("favorite", 96, 35, F(1)),
                                 ("mixed", 144, 100000, F(5, 4)),
                                 ("wide", 40, 1 << 180, F(13, 9))):
        sizes = tuple(rng.randrange(1, limit+1) for _ in range(n))
        orders = tuple(tuple(rng.sample(range(n), n)) for _ in range(7))
        yield label, sizes, orders, cap


def prepare(p, orders, cap):
    import fast
    import guarded
    import integer_factor as factor
    import integer_lottery as lot
    import planners
    import weighted

    args = p, orders, cap
    _, fav, f, d, _ = guarded._data(*args)
    ranked = tuple(sorted(range(len(p)), key=d.__getitem__))
    inputs = p, fav, f, ranked, d, cap
    ratio, witness, passes = fast.expected(*inputs)
    a, b = cap.numerator*ratio.denominator, cap.denominator*ratio.numerator
    q = cap.denominator*ratio.denominator
    limits = tuple(min(a*x, b*y) for x, y in zip(f, d))

    def original_lottery():
        base, y = weighted._targets(p, limits, F(1, q))
        return weighted._assemble(p, d, ratio, witness, base, y)

    methods = {
        "full": {
            "protect": lambda: guarded.protect(*args),
            "protect_fast": lambda: planners.protect_fast(*args),
            "jump_integer": lambda: lot.protect_jump_integer(*args),
            "integer": lambda: lot.protect_integer(*args),
            "compact": lambda: factor.protect_compact(*args),
        },
        "lottery": {
            "fractions": original_lottery,
            "scaled": lambda: lot.from_scaled(p, d, ratio, witness, limits, q),
        },
        "factor": {
            "binary": lambda: fast.expected(*inputs),
            "prefix": lambda: factor.expected_integer(*inputs),
        },
    }
    jump = guarded.protect(*args)
    binary = planners.protect_fast(*args)
    require((jump.order, jump.deterministic, jump.lottery.ratio, jump.lottery.expected) ==
            (binary.order, binary.deterministic, ratio, binary.lottery.expected), "references")
    refs = {"protect": jump, "protect_fast": binary, "jump_integer": jump,
            "integer": binary, "compact": binary,
            "fractions": binary.lottery, "scaled": binary.lottery,
            "binary": (ratio, witness, passes), "prefix": (ratio, witness, passes)}
    return methods, refs


def run(timed):
    import balance  # include the order generator's source in untimed verification
    import fixture

    archive = fixture.load()
    rng = Random(SEED)
    records = []
    for label, costs, orders, cap in instances(archive):
        methods, refs = prepare(costs, orders, cap)
        record = dict(name=label, n=len(costs), orders=len(orders), cap=str(cap),
                      inputs=fingerprint((costs, orders, cap)),
                      results={k: fingerprint(v) for k, v in refs.items()}, trials={})
        for group, names in GROUPS.items():
            require(tuple(methods[group]) == names, "method roster")
            for k in names:
                require(methods[group][k]() == refs[k], f"{label} {k} mismatch")
            trials = []
            if timed:
                for flag, order in schedule(group, rng):
                    ns = {}
                    for k in order:
                        call = methods[group][k]
                        start = perf_counter_ns()
                        result = call()
                        ns[k] = perf_counter_ns()-start
                        require(result == refs[k], f"{label} {k} changed")
                        del result
                    if flag:
                        trials.append(dict(order=order, ns=ns))
            record["trials"][group] = trials
        records.append(record)
    sources = {name: public_digest(sys.modules[name].__file__)
               for name in ("balance", "fixture", "fast", "guarded", "planners", "order_only",
                            "weighted", "integer_factor", "integer_lottery")}
    sources["benchmark"] = public_digest(__file__)
    return dict(seed=SEED, fixture=fixture.FIXTURE_SHA256, sources=sources, cases=records,
                platform=[platform.python_implementation(), platform.python_version(),
                          platform.system(), platform.machine()])


def summary(data):
    import balance

    rng = Random(SEED)
    out = []
    for case in data["cases"]:
        meds = {}
        require(set(case["trials"]) == set(GROUPS), "phase names")
        for group, names in GROUPS.items():
            rounds = case["trials"][group]
            orders = [r["order"] for r in rounds]
            expected = [order for timed, order in schedule(group, rng) if timed]
            require(orders == expected and len(orders) == (10 if group == "full" else 12),
                    "trial order")
            for start in range(0, len(orders), 2*len(names)):
                balance.check_balance(orders[start:start+2*len(names)], names)
            for trial in rounds:
                require(set(trial["ns"]) == set(names) and
                        all(type(v) is int and v > 0 for v in trial["ns"].values()), "timing")
            for k in names:
                samples = sorted(r["ns"][k] for r in rounds)
                j = len(samples)//2
                meds[k] = samples[j-1] + samples[j]
        out.append(dict(name=case["name"], median_ns_x2=meds,
                        protect_over_compact=meds["protect"]/meds["compact"],
                        binary_over_compact=meds["protect_fast"]/meds["compact"],
                        lottery_factor=meds["fractions"]/meds["scaled"],
                        solver_factor=meds["binary"]/meds["prefix"]))
    return out


def verify(data):
    expected = run(False)
    require(data["summary"] == summary(data), "summary mismatch")
    require(data["digest"] == fingerprint({k: v for k, v in data.items() if k != "digest"}),
            "record digest")
    for key in ("sources", "fixture", "seed"):
        require(data[key] == expected[key], f"{key} differs")
    for stored, current in zip(data["cases"], expected["cases"], strict=True):
        require(dict(stored, trials=current["trials"]) == current,
                "case definition, answer or fingerprint differs")


def report(data):
    print("Python and platform", *data["platform"])
    print("Median microseconds for full plans, isolated lottery and isolated solver")
    print()
    keys = [k for names in GROUPS.values() for k in names]
    print("Case |", " | ".join(keys), "| fast/compact | lottery gain | solver gain")
    print("---|" + "---:|"*(len(keys)+3))
    for r in data["summary"]:
        print(r["name"], "|", " | ".join(f"{r['median_ns_x2'][k]/2000:.2f}" for k in keys),
              f"| {r['binary_over_compact']:.2f}× | {r['lottery_factor']:.2f}×",
              f"| {r['solver_factor']:.2f}×")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=HERE.parents[2])
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true")
    group.add_argument("--json", action="store_true")
    group.add_argument("--verify", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    sys.path[:0] = [str(HERE), str(repo/"labs/ranked_search/weighted"),
                    str(repo/"benchmarks/weighted-search"), str(repo/"benchmarks")]
    if args.verify:
        data = json.loads(args.verify.read_bytes())
        verify(data)
        report(data)
        return
    data = run(not args.check)
    if args.check:
        print("OK. All full planners, lottery builders and ratio solvers agree.")
        return
    data["summary"] = summary(data)
    data["digest"] = fingerprint(data)
    if args.json:
        print(json.dumps(data, separators=(",", ":"), allow_nan=False))
    else:
        report(data)


if __name__ == "__main__":
    main()
