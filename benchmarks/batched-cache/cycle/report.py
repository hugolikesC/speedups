"""Verify cycle trials and rebuild the paired timing tables."""
import clock as c
import tables as t


def main():
    data = []
    for tag, version in t.VERSIONS.items():
        run = c.load(c.HERE / (tag + ".json"))
        t.require(run["python"] == version, "version in file name")
        data.append(run)
    print("""# Cost of grouping a 4,112-request cycle

[Protocol](README.md). Calls count evaluations of the underlying function.
Each row uses the same ordered stream for every method. Short first places
the partial group of 16 before 64 full groups of 64. Optimal pays to choose
the group boundaries for minimum call count, and then executes the groups.
None of these methods knows future values. Grouping requires a producer
that can defer the next output, unlike a synchronous request interface.
""")
    t.table("IDs", *c.METHODS)
    for row in data[0]["cases"][:len(c.COUNTS)]:
        t.row(row["ids"], *(row["calls"][key] for key in c.METHODS))
    print("""
## Complete elapsed times in milliseconds

Medians of 14 measured calls, after two warmups. Time includes construction,
evaluation, lookup, any grouping and final list assembly. Table and JSON
produce the same integer results. The last columns divide baseline time by
short-first time. Ratios larger than one favor grouping.
""")
    t.table("Python", "Task", "IDs", *c.METHODS, "Direct ratio", "LRU16 ratio", "LRU17 ratio")
    for run in data:
        for row in run["cases"]:
            times = {key: t.median2(row, key) for key in c.METHODS}
            t.row(run["python"], row["price"], row["ids"], *(t.ms(v) for v in times.values()),
                  *(f"{times[key]/times['short_first']:.3f}" for key in ("direct", "lru16", "lru17")))
    print()
    print("Raw trials for " + ", ".join(f"[{version}]({tag}.json)"
          for tag, version in t.VERSIONS.items()) + ".")


if __name__ == "__main__":
    main()
