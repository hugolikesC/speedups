"""Verify dictionary benchmark results and show every comparator and stream."""
from statistics import median

import trial as s
from sequence_report import ms, table


def main():
    print("# Compact UTF-8 objects from changing dictionaries\n")
    print("The [decision](CHOICE.md) selected the stateless writer A on six development "
          "programs with two seeds each. Test means eleven further designs with two seeds "
          "each. Project means three [exports of actual timing records](project/README.md). "
          "Each application hands the same already prepared dictionaries to every method. "
          "Keys and order can change. A new writer starts each pass. All replies must match "
          "the original compact UTF-8 bytes exactly. No sorting, newline or conversion to "
          "pairs is required. See the [plan](PLAN.md).\n")
    print("The [controls](trial.py) use direct orjson.dumps, UltraJSON with literal UTF-8 "
          "and forward slashes, or a configured Python JSONEncoder. Both text encoders "
          "include conversion to bytes. The checked writers handle a subset of JSON "
          "with only scalar fields. The general encoders can accept many more shapes. "
          "This measures valid input. An excluded stream contributes to neither side "
          "of its library comparison. Best picks the lowest eligible direct median "
          "per stream, separately for each clock.\n")
    workloads, comparisons, skipped, details, builds = [], [], [], [], []
    for group in ("development", "test", "project"):
        path = group + ".json"
        record = s.verify(s.t.read(s.HERE / path))
        s.t.need(record["group"] == group, "record")
        title = f"[{group}]({path})"
        meta = {k: case["info"]["stats"] for k, case in record["cases"].items()}
        totals = [sum(x[k] for x in meta.values()) for k in (
            "frames", "fields", "wire_bytes", "layout_resets", "order_resets",
            "adjacent_repeats", "changed_literals")]
        workloads.append([title, len(meta), *(f"{x:,}" for x in totals)])
        for method, build in record["builds"].items():
            builds.append([group, method, ms(build["build_ns"]), ms(build["load_ns"])])
        for key, case in record["cases"].items():
            for method, why in case["excluded"].items():
                skipped.append([group, key, method, why["frame"], why["issue"]])
        chosen = record["choice"] or s.choose(record)
        s.t.need(chosen["selected"] == "A", "selection")
        for column, clock in ((1, "Full"), (0, "First")):
            rows = s.costs(record, column)
            for base in (*s.CONTROLS, "Best"):
                eligible = [x for x in rows.values() if base in x]
                if not eligible:
                    continue
                a, b = (sum(x[m] for x in eligible) for m in (base, "A"))
                ratios = [x[base] / x["A"] for x in eligible]
                comparisons.append([group, clock, base, len(ratios), ms(a), ms(b),
                                    f"{a/b:.3f}×", sum(v > 1 for v in ratios),
                                    f"{min(ratios):.3f}×", f"{median(ratios):.3f}×",
                                    f"{max(ratios):.3f}×"])
            if column:
                details.append((group, meta, rows))
    print("## Inputs and replies\n")
    print("Layout changes include additions, removals and changes of order. "
          "Order only counts changes without membership changes. Changed values "
          "count different JSON literals on keys shared by consecutive frames. "
          "The [analyzer](C/README.md) also accounts for reusable bytes and "
          "cases where equal Python values have different JSON spellings.\n")
    table(["Set", "Streams", "Replies", "Fields", "Bytes", "Layout changes",
           "Order only", "Repeated replies", "Changed values"], workloads)
    print("## Times in milliseconds\n")
    print(f"CPython {record['python']} on {record['system']} {record['machine']}, "
          f"orjson {s.EXTERNAL['orjson']}, UltraJSON {s.EXTERNAL['ujson']}. "
          "One warm pass precedes eight balanced rounds. Total times are sums "
          "of per-stream medians. Full includes creation, all replies and release. "
          "First stops after the first complete reply. Both exclude compilation, "
          "library imports and loading. Overall divides the comparison total by "
          "A's time, with ratios above one favoring A. Wins count strictly lower "
          "medians for A. Min, middle and max describe individual ratios.\n")
    table(["Set", "Clock", "Compared with", "Streams", "Control", "A", "Overall", "Wins",
           "Min", "Middle", "Max"], comparisons)
    if skipped:
        table(["Set", "Stream", "Library", "First frame", "Reason"], skipped)
    else:
        print("All libraries produced the required bytes on all streams. No exclusions.\n")
    print("## Native builds\n")
    print("One observation per candidate and recording. Each uses a new temporary "
          "file. Loading an existing binary again can have a different cost.\n")
    table(["Set", "Writer", "Build ms", "First load ms"], builds)
    for group, info, rows in details:
        print(f"## {group.capitalize()} in detail\n")
        print("Complete median times in ms. Sub-millisecond comparisons can be "
              "sensitive to measurement order and the objects used to build the input.\n")
        table(["Stream", "Bytes", "Layout changes", *s.METHODS, "orjson / A"],
              [[key, f"{info[key]['wire_bytes']:,}", info[key]["layout_resets"],
                *(ms(r[m]) if m in r else "excluded" for m in s.METHODS),
                f"{r['orjson']/r['A']:.3f}×" if "orjson" in r else "excluded"]
               for key, r in rows.items()])


if __name__ == "__main__":
    main()
