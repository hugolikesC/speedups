"""Verify cold-stream timings and show every paired comparison."""
import compare as c
from compare import tables as t


def groups():
    for split, (_, _, seeds) in c.SUITES.items():
        for tag in t.VERSIONS:
            files, runs = t.load(c.HERE, split, tag, seeds, c.verify)
            group = t.comparison(files, runs, controls=c.CONTROLS)
            for method in ("V", "validate"):
                t.require(group["work"][method] == group["work"]["package"], "work totals")
            yield group


def main():
    data = list(groups())
    print("""# Last-read validation in the package

[Protocol and reproduction](README.md). Each observation is a complete cold
stream. The initial and retest suites contain twelve application streams each.
Imports and editions cover two earlier pairs of source-history tasks. Each
suite has two seeds. The four controls are direct execution, a simple loop
over previous reads, the original V prototype and the default TrackedMap.
Each run includes the first evaluation, the edits and all the output lists.
All 24 recordings passed the source, work, trial and balance checks.
""")
    print(t.DEFINITIONS)
    t.summary(data, "package")
    print("## What changed against existing validators?\n")
    t.table("Split", "Python", "validate ms", "V ms", "tracked ms", "Package ms",
            "validate / package", "V / package", "tracked / package")
    for g in data:
        ts = g["totals"]
        names = ("validate", "V", "tracked")
        t.row(g["split"], g["version"], *(t.ms(ts[k]) for k in names), t.ms(ts["package"]),
              *(f"{ts[k]/ts['package']:.4f}" for k in names))
    print()
    for g in data:
        t.detail(g, "package", ("validate", "V", "tracked"))
    print("[API contract and example](../../../docs/validated.md)")


if __name__ == "__main__":
    main()
