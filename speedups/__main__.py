"""Local demonstrations and explicit builds for the Speedups package."""
from __future__ import annotations

from .accelerator import Accelerator


def demo(engine):
    """Rank a scanner's incoming order positions before and after a stock change."""
    from json import loads

    clean = engine.map(lambda b: None if b == 44 else b).then(
        lambda b: None if b is None else b - 32 if 97 <= b <= 122 else b
    ).bytes()
    codes = clean(b"a,b,C,a")
    items = tuple(codes)
    stock = {"A": 12, "B": 8, "C": 6}

    def available(code, read):
        return read(chr(code))

    def boxes(units):
        return units // 4

    ranking = engine.watch(available, stock).then(boxes).top(2)
    display = ranking.emit(("first", "second"), style="object")
    integer = ranking.as_integers().emit(("first", "second"), style="object")
    frames = []
    for change, expected in (({}, (0, 3)), ({"C": 16}, (2, 0)), ({}, (2, 0))):
        encoded = display(items, change)
        reply = loads(encoded)
        positions = (reply["first"], reply["second"])
        if positions != expected or integer(items, change) != encoded:
            raise AssertionError("the stock rankings disagree")
        frames.append({"changes": change, "positions": positions,
                       "evaluations": display.stats.evaluations,
                       "route": display.stats.strategy})
    return {"orders": codes.decode("ascii"), "integer_backend": integer.backend,
            "frames": frames}


def compare():
    """Calibrate on four jobs, then time the selected path on two other sizes."""
    from statistics import median
    from time import perf_counter_ns

    engine = Accelerator()

    def adjust(value):
        return (value * 3 + 17) % 256

    def direct(block):
        return bytes(map(adjust, block))

    def translated(block):
        return engine.map(adjust).bytes()(block)

    samples = (b"abcd", b"longer", bytes(range(256)) * 32, b"abcd" * 4096)
    choice = engine.tune(direct, {"table": translated}, samples,
                         group=lambda data: len(data) >= 1024)
    rows = []
    for block in (b"sample text", bytes(range(255, -1, -1)) * 64 + b"end"):
        expected = direct(block)
        pairs = {"reference": direct, "chosen": choice}
        times = {name: [] for name in pairs}
        for i in range(10):
            for name in (pairs if i % 2 == 0 else reversed(pairs)):
                run = pairs[name]
                start = perf_counter_ns()
                got = run(block)
                ns = perf_counter_ns() - start
                if got != expected:
                    raise AssertionError("the held example changed")
                times[name].append(ns)
                del got
        base, selected = (median(t) for t in times.values())
        rows.append({"bytes": len(block), "choice": choice.name_for(block),
                     "reference_ns": base, "selected_ns": selected,
                     "ratio": base / selected if selected else None})
    return {"calibration_ns": choice.elapsed_ns, "jobs": rows}


def plan(engine):
    """Train from one declared calculation, then check two unseen reports."""
    from json import loads

    labels = tuple(f"stock-{i}" for i in range(32))
    initial = {label: (i * 17 + 23) % 65 for i, label in enumerate(labels)}
    ranked = (engine.watch(lambda item, read: read(labels[item]), initial)
              .then(lambda n: n // 4)
              .top(2)
              .emit(("first", "second"), style="object"))
    jobs = ranked.streams(integers=True, size=len(labels))

    def report(count, width, offset):
        orders = tuple((i * 7 + offset) % len(labels) for i in range(width))
        return tuple((orders, {labels[(step + offset) % len(labels)]: 76 + 4 * step})
                     for step in range(count))

    def band(job):
        return "long" if len(job) >= 4 else "short"

    samples = (report(1, 6, 0), report(2, 9, 1),
               report(6, 256, 2), report(8, 512, 3))
    choice = jobs.tune(samples, group=band)
    saved = choice.profile("stock-1")
    later = jobs.restore(saved, revision="stock-1", group=band)
    if later.timings or later.decisions != choice.decisions:
        raise AssertionError("profile round trip changed the plan")
    reports = []
    for job in (report(1, 12, 4), report(10, 384, 5)):
        expected = jobs.reference(job)
        if choice(job) != expected or later(job) != expected:
            raise AssertionError("held ranking changed")
        reports.append({"group": band(job), "frames": len(job), "items": len(job[0][0]),
                        "choice": later.name_for(job), "last": loads(expected[-1])})
    return {"methods": jobs.methods, "profile_bytes": len(saved),
            "calibration_ns": choice.elapsed_ns, "reports": reports}


def main(argv=None):
    import argparse
    import json
    from tempfile import TemporaryDirectory

    parser = argparse.ArgumentParser(
        prog="python -m speedups", description="Try the accelerator on local sample data.")
    modes = parser.add_subparsers(dest="command", required=True)
    example = modes.add_parser("demo", help="check a scanner and stock-ranking pipeline")
    planner = modes.add_parser("plan", help="select and restore a complete report pipeline")
    for command in (example, planner):
        command.add_argument("--native", action="store_true",
                             help="compile trusted bundled sources into a temporary folder")
    local = modes.add_parser("compare", help="compare a local loop and a tuned translator")
    local.add_argument("--json", action="store_true", help="print machine-readable results")
    build = modes.add_parser("build", help="compile optional extensions and print their paths as JSON")
    build.add_argument("directory", help="a new or empty output directory")
    args = parser.parse_args(argv)
    if args.command == "build":
        paths = Accelerator.build_all(args.directory)
        data = {name: str(value) for name, value in paths._asdict().items()}
    elif args.command in ("demo", "plan"):
        verify = args.command == "demo"
        run = demo if verify else plan
        if args.native:
            with TemporaryDirectory() as directory:
                paths = Accelerator.build_all(directory)
                data = run(Accelerator.from_native(*paths, verify=verify))
        else:
            data = run(Accelerator(verify=verify))
    else:
        data = compare()
        if not args.json:
            print(f"Calibration took {data['calibration_ns'] / 1e6:.3f} ms.")
            print("  Bytes   Chosen        Reference     Selected      Ratio")
            for job in data["jobs"]:
                ratio = "n/a" if job["ratio"] is None else f"{job['ratio']:.2f}x"
                print(f"{job['bytes']:7}   {job['choice']:<10} "
                      f"{job['reference_ns'] / 1e3:10.2f} us "
                      f"{job['selected_ns'] / 1e3:9.2f} us {ratio:>10}")
            print("Ten local calls per method and size. Medians include dispatch.")
            print("A ratio above 1 favors selection. Calibration is charged separately.")
            return
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
