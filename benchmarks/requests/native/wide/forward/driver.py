"""Prospective follow-up for B and Hybrid with eight unseen input streams."""
from __future__ import annotations

import argparse
import gc
from pathlib import Path
import platform
import re
from statistics import median
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
WIDE = HERE.parent
sys.path.insert(0, str(WIDE / "hybrid"))
import study as h
from study import protocol, t, w
sys.path.insert(0, str(WIDE.parents[2]))
import edit_trials as e

FILES = ("one.py", "two.py", "three.py", "four.py")
SEEDS = (641093, 573499)


def evidence():
    locked = t.read(HERE / "sources.json")
    t.need(locked["new"] == e.pins(HERE, FILES) and
           locked["earlier"] == e.pins(WIDE, ["hybrid/study.py", "hybrid/queries.c",
                                              "sources.json", "forward/PLAN.md"]), "inputs")
    return dict(original=w.evidence("development"), commit=locked,
                current=e.pins(HERE, ["driver.py", "check.py", "../confirm.py",
                                      "../../../../edit_trials.py"]))


def samples(engines=None):
    validator = t.module(WIDE, "F/validate.py")
    seen = set()
    for file in FILES:
        app = t.module(HERE, file)
        for seed in SEEDS:
            ((name, sample),) = app.cases(seed).items()
            key = f"{Path(file).stem}/{name}/{seed}"
            t.need(re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", name) and key not in seen, key)
            seen.add(key)
            source = protocol.signature(sample)
            expected = validator.validate(sample)
            initial, count, _, frames = sample
            info = dict(inputs=len(initial), questions=count, frames=len(frames),
                        writes=sum(len(edits) for edits, _ in frames),
                        requests=sum(len(r) for _, r in frames),
                        work=t.module(WIDE, "C/analysis.py").describe(sample),
                        inputs_sha256=source, output=t.digest(ascii(expected).encode("ascii")))
            info["control"] = protocol.count_calls(app.special, sample, expected)
            makers = None
            if engines is not None:
                makers = dict(engines, Control=app.special)
                calls = {k: protocol.count_calls(make, sample, expected) for k, make in makers.items()}
                t.need(calls["Masked"] == info["work"]["modulo_calls"], key + " collisions")
                h.instrument(engines, sample, expected, calls)
                info["calls"] = calls
            t.need(protocol.signature(sample) == source, key + " input mutation")
            yield key, sample, info, expected, makers
    t.need(len(seen) == 8, "application count")


def record(folder):
    runtime = e.platform_info()
    sources = evidence()
    engines, builds = h.factories(folder, "measure")
    cases = {}
    for key, sample, info, expected, makers in samples(engines):
        print(key, flush=True)
        rows = []
        gc.collect()
        for order in h.orders(key):
            times = {}
            for name in order:
                gc.collect(0)
                times[name], replies = protocol.timed(makers[name], sample)
                protocol.compare(replies, expected, (key, name))
                del replies
                t.need(info["inputs_sha256"] == protocol.signature(sample), "changed stream")
            rows.append(dict(order=order, ns=times))
        cases[key] = dict(info=info, rows=rows)
    return e.seal(dict(sources=sources, runtime=runtime, builds=builds, cases=cases))


def verify(data, engines=None):
    r = e.unseal(data)
    t.need(set(r) == {"sources", "runtime", "builds", "cases"} and
           r["sources"] == evidence(), "source fingerprints")
    e.check_platform(r["runtime"])
    builds = r["builds"]
    t.need(set(builds) == set(h.NATIVE) and
           len({b["binary_sha256"] for b in builds.values()}) == len(h.NATIVE), "binaries")
    for b in builds.values():
        t.need(set(b) == {"binary_sha256", "load_ns", "build_ns"} and
               re.fullmatch("[a-f0-9]{64}", b["binary_sha256"]) and
               all(type(b[k]) is int and b[k] > 0 for k in ("load_ns", "build_ns")), "build")
    seen = set()
    for key, sample, info, expected, makers in samples(engines):
        seen.add(key)
        case = r["cases"][key]
        actual = case["info"]
        counts = actual["calls"]
        t.need(set(counts) == set(h.METHODS) and
               all(type(n) is int and n >= 0 for n in counts.values()) and
               counts["E"] == counts["Hybrid"] and counts["Control"] == info["control"] and
               counts["Masked"] == info["work"]["modulo_calls"], key + " work")
        info.setdefault("calls", counts)
        t.need(t.wire(actual) == t.wire(info) and set(case) == {"info", "rows"}, key)
        for row, order in zip(case["rows"], h.orders(key), strict=True):
            t.need(set(row) == {"order", "ns"} and row["order"] == order and
                   set(row["ns"]) == set(h.METHODS) and
                   all(type(n) is int and n > 0 for n in row["ns"].values()), key + " rounds")
    t.need(seen == r["cases"].keys(), "all applications")
    return r


def times(row):
    return {name: median(r["ns"][name] for r in row["rows"][1:]) for name in h.METHODS}


def table(columns, rows):
    print("| " + " | ".join(columns) + " |")
    print("|" + "---|" * len(columns))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def report():
    print("# B and Hybrid on four additional applications\n")
    print("The [protocol](PLAN.md) fixed the primary comparison of B with Masked after a "
          "[previous experiment](../RESULTS.md). Ratios divide the baseline by the method. "
          "Above one favors the method. Each total sums eight stream medians, in milliseconds. "
          "A pair of seeds shares one application design. Control uses its own specialist.\n")
    common = None
    for version in ("313", "315"):
        path = f"py{version}.json"
        data = verify(t.read(HERE/path))
        t.need("".join(data["runtime"]["python"].split(".")[:2]) == version, "version")
        cases = data["cases"]
        info = t.fingerprint({k: row["info"] for k, row in cases.items()})
        t.need(common is None or info == common, "identical applications")
        common = info
        by_key = {key: times(row) for key, row in sorted(cases.items())}
        totals = {n: sum(row[n] for row in by_key.values()) for n in h.METHODS}
        print(f"## CPython [{data['runtime']['python']}]({path})\n")
        comparisons = []
        for name, base in (("B", "Masked"), ("Hybrid", "Masked"), ("Hybrid", "E"),
                           ("B", "NativeDirect"), ("B", "Control"), ("Hybrid", "Control")):
            ratios = [v[base]/v[name] for v in by_key.values()]
            comparisons.append([name, base, f"{totals[base]/totals[name]:.3f}×",
                                sum(x > 1 for x in ratios), sum(x < 1 for x in ratios),
                                f"{min(ratios):.3f}×", f"{max(ratios):.3f}×"])
        table(["Method", "Baseline", "Ratio", "Wins", "Losses", "Min", "Max"], comparisons)
        table(["Stream", *h.METHODS], ([key, *(f"{v[n]/1e6:.3f}" for n in h.METHODS)]
              for key, v in [*by_key.items(), ("Total", totals)]))
    print("## Calls to application code\n")
    table(["Stream", "Requests", *h.METHODS],
          ([key, row["info"]["requests"], *(row["info"]["calls"][n] for n in h.METHODS)]
           for key, row in sorted(cases.items())))
    print("Timing includes a new engine, edits, all replies and release, with extensions already "
          "loaded. The warmup is excluded. Counts came from additional passes. "
          "The raw records include build and load observations and all measured rounds. "
          "A specialist can bypass the supplied callback. One arm64 Mac hosted both runs.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--measure", type=Path)
    group.add_argument("--audit", action="store_true")
    group.add_argument("--report", action="store_true")
    group.add_argument("--replay", type=Path, nargs="+")
    group.add_argument("--verify", type=Path, nargs="+")
    args = parser.parse_args()
    if not __debug__ or args.measure and args.measure.exists():
        parser.error("enable checks and choose an unused output path")
    if args.report:
        return report()
    with TemporaryDirectory() as folder:
        root = Path(folder)
        if args.measure:
            data = record(root)
            verify(data)
            t.save(args.measure, data)
            return
        if args.audit:
            evidence()
            for key, *_ in samples(h.factories(root, "replay")[0]):
                print("Checked", key, flush=True)
            return
        engines = h.factories(root, "replay")[0] if args.replay else None
        for path in args.verify or args.replay:
            verify(t.read(path), engines)
            print("Checked", path.name)


if __name__ == "__main__":
    main()
