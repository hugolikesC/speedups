"""Print the report only after source, metadata and clock validation."""
import argparse
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t


def twice(samples):
    values = sorted(samples)
    mid = len(values) // 2
    return values[mid-1] + values[mid]


def ratio(ref, cost):
    return f"{ref/cost:.4f}"


def relation(cost, ref):
    return "win" if cost < ref else "loss" if cost > ref else "tie"


def history(data):
    native = data["build"] is not None
    clocks = data["jobs"]["history"]["ns"]
    totals = {k: twice([pair[0] for pair in v[1:]]) for k, v in clocks.items()}
    best = min(t.FULL, key=totals.get)
    current = totals["WordRanking"]
    print(f"### Complete ranking stream\n\nThe fastest full control was **{best}**. "
          "The first-answer median includes all setup. Min and max cover "
          "the scored complete passes.\n")
    print("Method | Total ms | Min–max ms | First µs | Full/total | Current/total | vs current")
    print("---|---:|---:|---:|---:|---:|---")
    for name in t.history_methods(native):
        values = clocks[name][1:]
        first = twice([x[1] for x in values])
        total = totals[name]
        interval = f"{min(x[0] for x in values)/1e6:.4f}–{max(x[0] for x in values)/1e6:.4f}"
        print(name, f"{total/2e6:.5f}", interval, f"{first/2000:.4f}",
              ratio(totals[best], total), ratio(current, total), relation(total, current),
              sep=" | ")
    print()


def comparison(rows, method, group):
    controls = ("Scalar", "Power") if method == "Python" else ("Scalar", "Power", "Python")
    pairs = [(min(values[m] for m in controls), values[method]) for values in rows]
    ratios = [a / b for a, b in pairs]
    wins = sum(a > b for a, b in pairs)
    ties = sum(a == b for a, b in pairs)
    n = len(pairs)
    gm = math.exp(math.fsum(map(math.log, ratios)) / n)
    print(group, method, n, f"{wins}/{ties}/{n-wins-ties}", f"{gm:.4f}",
          f"{min(ratios):.4f}–{max(ratios):.4f}", sep=" | ")


def boundaries(data):
    native = data["build"] is not None
    keys = data["sequence"][1:]
    medians = {k: {name: twice(v[1:]) for name, v in data["jobs"][k]["ns"].items()}
               for k in keys}
    print("### Exact contiguous replacements\n")
    print("Python compares with the faster of Scalar and Power in each batch. "
          "Native compares with the fastest of all three Python methods. "
          "GM weights each batch equally. The main aggregate and type groups "
          "exclude object identity. Equal but separately allocated inputs remain.\n")
    print("Inputs | Method | Batches | Wins/ties/losses | GM | Range")
    print("---|---|---:|---:|---:|---:")
    ordinary = [key for key in keys if not key.endswith("/identity")]
    groups = {"Distinct objects": ordinary, "Identity": [k for k in keys if k not in ordinary]}
    groups.update({kind: [k for k in ordinary if k.startswith(kind + "/")] for kind in t.pairs.KINDS})
    for group, selected in groups.items():
        if selected:
            for m in t.cut_methods(native)[2:]:
                comparison([medians[k] for k in selected], m, group)

    print("\nEvery row gives median batch time divided by the number of pairs, "
          "in nanoseconds per pair. Size counts units in the base document. "
          "The longer member of an insertion, deletion or append adds three units.\n")
    extra = " | Best/Native" if native else ""
    print("Kind/size/profile | Pairs | " + " | ".join(t.cut_methods(native)) + " | Best/Python" + extra)
    print("---|" + "|".join(["---:"] * (7 if native else 5)))
    for key in keys:
        row = medians[key]
        n = data["jobs"][key]["input"]["count"]
        ref = min(row["Scalar"], row["Power"])
        cells = [f"{row[m]/(2*n):.2f}" for m in t.cut_methods(native)]
        cells.append(ratio(ref, row["Python"]))
        if native:
            cells.append(ratio(min(ref, row["Python"]), row["Native"]))
        print(key, n, *cells, sep=" | ")
    print()


def render(records):
    t.verify(records)
    first = records[0]["jobs"]["history"]["input"]
    same = records[0]["build"] is not None
    t.need(all((d["build"] is not None) == same for d in records), "mixed backend modes")
    print("# Locating edits and ranking a changing vocabulary\n")
    print(f"The known public history has {first['snapshots']} complete snapshots, "
          f"{first['bytes']:,} bytes, {first['ids']} initial identifiers and "
          f"{first['k']} answers per snapshot. The primary measure is time to "
          "discover the vocabulary and return all ordered rankings. Separate "
          "synthetic batches isolate boundary discovery. A ratio above one favors "
          "the denominator. All comparisons use unrounded medians.\n")
    print("## Work inside the ranking stream\n")
    print("Region policy | Recounts | Patches | Repeats | Gaps | Old bytes | New bytes | Classified bytes")
    print("---|---:|---:|---:|---:|---:|---:|---:")
    for name, policy in (("Current and peel", "WordRanking"), ("Maximal bounds", "PyBounds")):
        row = first["work"][policy]
        print(name, *(row[k] for k in ("recounts", "patched", "identical", "gaps", "removed",
                                      "added", "classified_bytes")), sep=" | ")
    print("\nClassified bytes include full recounts and the separator padding between "
          "patches. They omit boundary comparisons and ranking work. Timings include "
          "those costs. Compiling and loading an optional native module happen separately.\n")
    for data in records:
        env, build = data["runtime"], data["build"]
        print(f"## CPython {env['python']} on {env['os']} {env['machine']}\n")
        print("Record SHA-256", t.digest(data))
        if build:
            print("\nNative build SHA-256", build["sha256"])
        print()
        history(data)
        boundaries(data)
    print("The history is a single known application. Exact prefix and suffix "
          "trimming can leave a large unchanged middle. Wall time also covers "
          "checking token seams and maintaining rankings. The synthetic "
          "comparison by itself cannot establish a speedup for applications.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", type=Path)
    args = parser.parse_args()
    records = [t.base.read(p) for p in args.files or (t.HERE / "py313.json", t.HERE / "py315.json")]
    if not args.files:
        t.need([r["runtime"]["python"].split(".")[1] for r in records] == ["13", "15"],
               "runtime pairing")
    render(records)


if __name__ == "__main__":
    main()
