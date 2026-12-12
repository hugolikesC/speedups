"""Verify the six-method package recordings and print comparisons and capacity costs."""
import compare
import scores

ENV = compare.setup(compare.HERE.parents[2])
import tables as t


def groups():
    for split in ("streams", "source"):
        for tag in t.VERSIONS:
            files, runs = t.load(compare.HERE, split, tag, ENV[0].SEEDS,
                                 lambda r: compare.verify(ENV, r))
            group = t.comparison(files, runs, controls=scores.CONTROLS)
            pooled = scores.summarize(runs)
            t.require(group["single"] == pooled["best_single_control_total"], "control")
            for key, values in pooled["methods"].items():
                t.require(group["totals"][key] == values["total_ns_x2"], "total")
                t.require(group["work"][key] == [values["calls"], values["reads"]], "work")
                direct = group["scores"][key]["Direct"]
                for field in ("wins", "ties", "wins_gt10", "geomean"):
                    t.require(direct[field] == values["vs_direct"][field], "direct " + field)
            yield group


def main():
    data = list(groups())
    print("""# Measuring the public TrackedMap on cold streams

Each call includes construction, application of every edit, all ordered answers
and the tracking needed to enforce capacity and reader lifetimes. These are
[separate measurements](README.md) from the eight-method study. Each median
uses twelve timed runs. The controls here are direct, flush, validate and
indexed. The focus is tracked with its default capacity. Bounded uses the
same code with 64 entries and 256 links. This supplemental study reuses
known inputs. The two source streams use earlier revisions of this repository.
""")
    print(t.DEFINITIONS)
    t.summary(data, "tracked")
    print("""## What did the space limits cost?

Counts sum over independent full streams. Entries and links sum the final
live counts across separate instances. An uncached evaluation read more
distinct fields than the cache could hold. Evictions remove previously
stored requests to make room for new entries. Invalidations retire entries
whose observed data changed. These counters exclude bytes in stored values.
""")
    t.table("Split", "Python", "Method", *scores.CUMULATIVE, "entries", "edges")
    for g in data:
        for m in scores.LIMITS:
            t.row(g["split"], g["version"], m,
                  *(sum(r["stats"][m][k] for _, r in g["records"])
                    for k in (*scores.CUMULATIVE, "entries", "edges")))
    print()
    for g in data:
        t.detail(g, "tracked", ("bounded", "indexed", "validate"))


if __name__ == "__main__":
    main()
