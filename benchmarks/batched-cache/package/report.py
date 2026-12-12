"""Rebuild paired whole-stream tables from the package timings."""
import compare as c
from compare import m, t

base = m.load("report.py")


def groups():
    for stage in m.STAGES:
        for k in m.CAPS:
            for tag in t.VERSIONS:
                paths, runs = t.load(c.HERE, f"{stage}-{k}", tag, m.SEEDS, c.verify)
                g = t.comparison(paths, runs, controls=m.SIMPLE)
                g.update(stage=stage, k=k)
                yield g


def main():
    data = list(groups())
    print("""# Does the package keep the savings after releasing old outputs?

This separate comparison reruns all four original controls alongside
[release](../lifetime/release.py) and [the package](../../../speedups/batched.py).
Both fixes give up their reference to the last output row on handoff.
The package also checks input types and handles StopIteration explicitly.
[Protocol](README.md). These timings use six methods and twelve measured
rounds. All streams start cold.
""")
    base.definitions()
    base.summary(data, "package")
    print("## Paired times with and without the fix\n")
    t.table("Suite", "K", "Python", "Scratch ms", "Release ms", "Package ms",
            "Scratch / release", "Scratch / package", "Calls for each")
    for g in data:
        sums = g["totals"]
        t.row(g["stage"], g["k"], g["version"],
              *(t.ms(sums[q]) for q in ("scratch", "release", "package")),
              *(f"{sums['scratch']/sums[q]:.4f}" for q in ("release", "package")),
              g["work"]["package"][0])
    print()
    for g in data:
        base.detail(g, "package")
    print("[API contract](../../../docs/batched.md)")


if __name__ == "__main__":
    main()
