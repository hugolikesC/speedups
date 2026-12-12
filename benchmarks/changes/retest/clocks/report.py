"""Offline verification and paired comparisons for lookahead after edits."""
import compare as c
import tables as t


def groups():
    signatures = {}
    for k in c.CAPS:
        for suite, (_, _, seeds) in c.SUITES.items():
            for tag in t.VERSIONS:
                paths, runs = t.load(c.HERE, f"{suite}-{k}", tag, seeds, c.verify)
                g = t.comparison(paths, runs, controls=("lru", "one", "mru", "tracked"))
                for seed, record in g["records"]:
                    key = suite, seed, k, record["name"]
                    t.require(signatures.setdefault(key, record["work"]) == record["work"],
                              "different work between interpreters")
                g.update(suite=suite, k=k)
                yield g


def overview(data):
    t.table("Suite", "Slots", "Python", "Direct ms", "Tracked ms", "LRU ms", "One ms",
            "Panel ms", "MRU ms", "LRU / One", "LRU / Panel", "Panel W/T/L", "Panel worst")
    for g in data:
        sums = g["totals"]
        score = t.score(g["times"]["lru"], g["times"]["panel"])
        w, ties = score["wins"], score["ties"]
        t.row(g["suite"], g["k"], g["version"],
              *(t.ms(sums[m]) for m in ("direct", "tracked", "lru", "one", "panel", "mru")),
              *(f"{sums['lru']/sums[m]:.4f}" for m in ("one", "panel")),
              f"{w}/{ties}/{score['observations']-w-ties}", f"{1/score['worst']:.3f}")
    print()


def main():
    data = list(groups())
    print("""# What did using the next requests cost?

[Study description](README.md). LRU, One, Panel and MRU share dependency
handling and the same capacity in answers. One inspects only the next ID.
Panel sees the rest of the current list. Tracked is the packaged reverse
index with an ample link budget. Direct recomputes every request. All
implementations start cold, apply every edit and produce ordered results.
Times are sums of medians in milliseconds. Each median uses twelve runs.

The two ratios and Panel W/T/L in this table compare with the matched LRU.
Panel worst is the greatest Panel time divided by LRU time in one observation.
""")
    overview(data)
    print("## Calls across both seeds\n")
    t.table("Suite", "Slots", "Direct", "LRU", "One", "Panel", "MRU", "One saved",
            "Panel saved", "Panel reads saved")
    for g in data:
        if g["version"] != t.VERSIONS["315"]:
            continue
        w = g["work"]
        t.row(g["suite"], g["k"], *(w[m][0] for m in ("direct", "lru", "one", "panel", "mru")),
              w["lru"][0]-w["one"][0], w["lru"][0]-w["panel"][0], w["lru"][1]-w["panel"][1])
    print()
    print("## Detail by suite, capacity and interpreter\n")
    print("Here Best chooses per observation from LRU, One, MRU and Tracked.\n")
    print(t.DEFINITIONS)
    for g in data:
        t.detail(g, "panel", ("lru", "one", "mru", "tracked"))
    print("[Back to the proof and call counts](../lookahead/README.md)")


if __name__ == "__main__":
    main()
