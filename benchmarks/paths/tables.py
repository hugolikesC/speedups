"""Render verified medians, full pairings and work boundaries."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t
from fixtures import HISTORY, require


def medians(row):
    twice = {}
    for col in t.NAMES:
        values = sorted(ns for round_ in row["rounds"] for name, ns in round_ if name == col)
        twice[col] = values[3] + values[4]
    return twice


def line(title, ns):
    best = min(t.NAMES[:-1], key=ns.get)
    times = " | ".join(f"{ns[m]/2e6:.5f}" for m in t.NAMES)
    print(f"{title} | {times} | {ns['Normal']/ns['Index']:.3f} | {best} | "
          f"{ns[best]/ns['Index']:.3f}")


def render(records):
    require(records, "at least one record")
    for data in records:
        t.verify(data)
    print("# Checking local Markdown targets\n")
    print("Total milliseconds include a fresh checker and its synchronous release. "
          "Inventory receives decoded targets. Pages adds discovery, reading, extraction "
          "and decoding. The two stages are separate tasks. The comparison excludes "
          "the other checks in the repository verifier.\n")
    print("Tree | Files | Dirs | Pages | Markdown bytes | Links | Distinct keys | Found")
    print("---|---:|---:|---:|---:|---:|---:|---:")
    for case in t.CASES:
        meta = records[0]["cases"][case]["metadata"]
        print(case, *(meta[m] for m in ("files", "dirs", "pages", "page_bytes",
                                        "links", "unique", "matches")), sep=" | ")
    print("\nRatios above one favor Index. Best uses the fastest control median in "
          "each row. History sums use a single control across the three historical trees. "
          "The fastest control may differ across trees, so strict wins against the best "
          "per tree are also counted. Comparisons use unrounded medians.\n")
    for data in records:
        env = data["runtime"]
        version = ".".join(map(str, env["python"]))
        cases = data["cases"]
        shapes = sorted({(r["components"], r["root_bytes"]) for r in cases.values()})
        print(f"## CPython {version} on {env['os']} {env['arch']}\n")
        print("Temporary root depth and byte length pairs were "
              + ", ".join(f"({d}, {n})" for d, n in shapes) + ".\n")
        for stage in t.STAGES:
            print(f"### {stage.title()}\n")
            print("Tree | Normal | Memo | Prefix | Index | Normal/Index | Best | Best/Index")
            print("---|---:|---:|---:|---:|---:|---|---:")
            history = []
            for case in t.CASES:
                ns = medians(cases[case]["stages"][stage])
                line(case, ns)
                if case in HISTORY:
                    history.append(ns)
            if history:
                line("History sum", {n: sum(x[n] for x in history) for n in t.NAMES})
                wins = sum(x["Index"] < min(x[n] for n in t.NAMES[:-1]) for x in history)
                print(f"\nIndex beat every control on {wins}/{len(history)} historical trees.\n")
    print("Page and directory caches may already be warm. Absolute root depth, local "
          "filesystem, interpreter and the shape of future projects can change the "
          "results. The three snapshots share one history. The small synthetic cases "
          "show specific trade-offs and have no weight in the history sums.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="*")
    args = parser.parse_args()
    paths = args.files or [t.HERE / "py313.json", t.HERE / "py315.json"]
    records = [t.read(p) for p in paths]
    if not args.files:
        require([d["runtime"]["python"][1] for d in records] == [13, 15], "runtime pairing")
    render(records)


if __name__ == "__main__":
    main()
