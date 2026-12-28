"""Offline Markdown report from the two checked interpreters."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial as t


def median2(values):
    center = sorted(values)
    t.need(len(center) == 10, "round count")
    return center[4] + center[5]


def block(record, index):
    runs = {m: [pair[index] for pair in record["ns"][m][1:]] for m in t.METHODS}
    med = {m: median2(xs) for m, xs in runs.items()}
    target = med["Incremental"]
    rows = ["### " + ("Complete stream" if not index else "Setup through first reply"), "",
            "| Method | Median ms | Min–max ms | Sum ms | Median / Incremental |",
            "| --- | ---: | ---: | ---: | ---: |"]
    for m, xs in runs.items():
        rows.append(f"| {m} | {med[m]/2e6:.6f} | {min(xs)/1e6:.6f}–{max(xs)/1e6:.6f} "
                    f"| {sum(xs)/1e6:.6f} | {med[m]/target:.4f}× |")
    controls = t.METHODS[:-1]
    best = min(med[m] for m in controls)
    winners = ", ".join(m for m in controls if med[m] == best)
    losses = ", ".join(m for m in controls if med[m] < target)
    ties = ", ".join(m for m in controls if med[m] == target)
    comparison = (f"Incremental took longer than {losses}." if losses
                  else "No control finished faster than Incremental.")
    if ties:
        comparison += f" Incremental tied {ties}."
    rows.extend(["", f"The lowest control median in hindsight came from {winners} at "
                 f"{best/target:.4f}× the Incremental median. {comparison}", ""])
    return rows


def render(paths):
    pin, (info, _, _) = t.lock(), t.reference()
    data = [t.validate(t.read(path), pin, info) for path in paths]
    t.need([r["runtime"]["python"].split(".")[1] for r in data] == ["13", "15"],
           "supply 3.13 then 3.15")
    work = info["work"]
    out = ["# Complete-document vocabulary ranking", "",
           f"The {info['snapshots']} known source revisions contain {info['bytes']:,} bytes. "
           f"The first revision defines {info['ids']} IDs. Each answer lists {info['k']} IDs.", "",
           f"Incremental passed {work['classified_bytes']:,} bytes to counting. "
           f"The {work['recounts']} full counts including setup used {work['recounted']:,} bytes. "
           f"The other {work['patched']} changed snapshots contributed {work['removed']:,} removed "
           f"and {work['added']:,} added bytes across {work['gaps']} interval pairs, plus "
           f"{work['padding']} separator bytes. The comparison and search costs are included "
           "in elapsed time and excluded from this byte diagnostic.", "",
           "Each table uses ten measured passes after one excluded warmup. Ratios above one "
           "favor Incremental. Comparisons use exact medians before rounding. "
           "The setup figure is the first part of each complete run.", ""]
    for record in data:
        env = record["runtime"]
        out += [f"## CPython {env['python']} on {env['os']} {env['machine']}", ""]
        out += block(record, 0) + block(record, 1)
    out += ["These measurements revisit one known history. Repeated passes and Python releases "
            "do not supply independent applications. See the [plan](PLAN.md) for scope.", "",
            f"Source manifest `{pin}`."]
    return "\n".join(out) + "\n"


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("files", nargs="*", type=Path, default=[HERE / "py313.json", HERE / "py315.json"])
    cli.add_argument("--out", type=Path)
    args = cli.parse_args(argv)
    report = render(args.files)
    if args.out is None:
        sys.stdout.write(report)
    else:
        with args.out.open("x", encoding="utf-8", newline="\n") as out:
            out.write(report)


if __name__ == "__main__":
    main()
