"""Build a single offline results explorer from two validated paired studies.

Run with Python -I -B -S. Uses only this checkout and the standard library.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / "benchmarks" / "accelerator"
PAIR = ("py313.json", "py315.json")


def integers():
    sys.path.insert(0, str(ROOT / "integers"))
    import tables as t

    paths = [t.t.HERE / name for name in PAIR]
    rendered = t.render(paths)
    if rendered != (t.t.HERE / "RESULTS.md").read_text(encoding="utf-8"):
        raise ValueError("integer table differs")
    entries, costs, good, excluded = t.pair([t.s.read(path) for path in paths])
    if len(good) != 99 or excluded:
        raise ValueError("integer evidence is incomplete")
    output = []
    for code in good:
        builds = {}
        for tag in t.BUILDS:
            builds[tag] = {}
            for load in t.o.KINDS:
                per_seed = []
                for seed in t.t.SEEDS:
                    medians = costs[code, tag, seed, load]
                    per_seed.append({name: medians[t.fastest(medians, name)]
                                     for name in t.GROUPS})
                builds[tag][load] = per_seed
        output.append(dict(code=code, title=entries[code]["label"],
                           family=t.o.FAMILY[code], builds=builds))
    return output


def selection():
    sys.path.insert(0, str(ROOT / "selection"))
    import tables as t

    records = [t.p.read(t.p.HERE / name) for name in PAIR]
    pin = t.e.locked()
    rendered = "\n".join(t.report(records, pin))
    if rendered != (t.p.HERE / "RESULTS.md").read_text(encoding="utf-8"):
        raise ValueError("selection table differs")
    entries, good, excluded, times = t.pair(records, pin)
    if len(good) != 99 or excluded:
        raise ValueError("selection evidence is incomplete")
    output = []
    for code in good:
        builds = {}
        for tag in t.e.BUILDS:
            entry = entries[tag][code]
            data = {}
            for policy in t.c.POLICIES:
                receipt = entry["fits"][policy]
                a, b = t.totals(times, tag, [code], policy)
                data[policy] = dict(base=a, live=b, setup=2*t.c.expense(receipt),
                                    fit=2*receipt["fit_ns"])
            builds[tag] = data
        output.append(dict(code=code, title=entries[t.e.BUILDS[0]][code]["label"],
                           builds=builds))
    return output


def collect(mode):
    # Both historical studies have their own "tables" and "evidence"
    # modules. Run each in an isolated interpreter with its own imports.
    raw = subprocess.check_output([sys.executable, "-I", "-B", "-S", __file__,
                                   "--data", mode])
    return json.loads(raw)


def render():
    data = {key: collect(key) for key in ("integers", "selection")}
    # Use the doubled integer medians from the official reporting code.
    packed = json.dumps(data, ensure_ascii=True, separators=(",", ":"), sort_keys=True)
    template = (HERE / "accelerator_view.html").read_text(encoding="utf-8")
    marker = "__MEASUREMENTS__"
    if template.count(marker) != 1:
        raise ValueError("expected one measurements placeholder")
    return template.replace(marker, packed.replace("<", r"\u003c")).encode("utf-8")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--out", type=Path, help="write a new self-contained HTML file")
    action.add_argument("--check", type=Path, help="check an existing HTML file byte for byte")
    action.add_argument("--data", choices=("integers", "selection"), help=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.data:
        print(json.dumps(integers() if args.data == "integers" else selection()))
        return
    page = render()
    if args.out:
        with args.out.open("xb") as stream:
            stream.write(page)
        print("Created", args.out.name, len(page), "bytes")
    else:
        if args.check.read_bytes() != page:
            raise SystemExit("Explorer differs from the verified studies or template")
        print("Verified all 99 rows in each study and both builds.")


if __name__ == "__main__":
    main()
