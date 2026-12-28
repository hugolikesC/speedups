"""Render the wheel launch measurements into an offline, interactive report."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "benchmarks" / "accelerator" / "installed"
sys.path.insert(0, str(STUDY))
import driver
import tables
import protocol as p


def render():
    pin = driver.locked()
    records = driver.verify(pin, [STUDY / f"py{key}.json" for key in p.PYTHONS])
    if tables.render(pin, records) != (STUDY / "RESULTS.md").read_text(encoding="utf-8"):
        raise ValueError("recorded table differs from regenerated report")
    data = {}
    for key in p.PYTHONS:
        source = records[key]
        name = source["runtime"]["python"]
        runs = []
        for case, (task, mix, size) in p.CASES.items():
            rows = tables.paired(source, "main", case)
            if len(rows) != 8:
                raise ValueError(f"incomplete {case}")
            entry = dict(task=task, mix=mix, n=size)
            for clock in tables.CLOCKS:
                # Keep integers at twice the median to preserve half-nanoseconds.
                d, c, port, native, wtl, gap = tables.cell(rows, clock)
                entry[clock] = dict(d=d, c=c, p=port, n=native, outcomes=wtl, gap=gap)
            runs.append(entry)
        local = tables.paired(source, "build", p.LOCAL)
        if len(local) != 4:
            raise ValueError("incomplete build study")
        data[name] = dict(runs=runs, build={
            c: [tables.median(local, arm, c) for arm in "LN"] for c in tables.CLOCKS
        })
    template = (HERE / "first.template.html").read_text(encoding="utf-8")
    if template.count("@@MEASUREMENTS@@") != 1:
        raise ValueError("missing or duplicate data slot")
    blob = json.dumps(data, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    page = template.replace("@@MEASUREMENTS@@", blob.replace("<", r"\u003c"))
    return page.encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--out", type=Path, help="write a new HTML file")
    action.add_argument("--check", type=Path, help="verify exact report bytes")
    args = parser.parse_args()
    raw = render()
    if args.out:
        with args.out.open("xb") as output:
            output.write(raw)
    elif raw != args.check.read_bytes():
        raise SystemExit("HTML report differs from recorded data or template")
    print("Verified two builds, 52 workload cells, two clocks and eight paired build comparisons.")


if __name__ == "__main__":
    main()
