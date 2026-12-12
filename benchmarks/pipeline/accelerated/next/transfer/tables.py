"""Compare the same calculators before and after the updated C writer."""
import driver as d
from sequence_report import ms, table


def main():
    print("# The fixed-label change inside complete programs\n")
    print("These [known programs and exports](PLAN.md) were measured again with both "
          "versions in each round. Original and Combined hold the application's hand "
          "calculator fixed. GraphOriginal and GraphCombined hold the package graph "
          "fixed. Fast is the optimized program with its own writer. Views are "
          "prepared tuples. Their clock excludes reading repositories and computing "
          "statistics. Compilation and loading are outside both clocks.\n")
    print("Times are sums of medians in ms. Full includes setup, all replies and "
          "release. First stops after the initial complete reply. Eight balanced "
          "rounds follow one warmup. A ratio above one favors the method. Wins and "
          "ties use individual stream medians. See the [driver](driver.py).\n")
    summary, details, workload = [], [], []
    for group in d.GROUPS:
        first = None
        if group == "apps":
            pairs = [("Original", "Combined"), ("GraphOriginal", "GraphCombined"),
                     ("Fast", "Combined"), ("Fast", "GraphCombined"),
                     ("Checked", "Combined"), ("Graph", "GraphCombined")]
        else:
            pairs = [("Original", "Combined"), ("Whole", "Combined"), ("Checked", "Combined"),
                     ("Quick", "Combined")]
        for tag in ("313", "315"):
            path = f"{group}-{tag}.json"
            rec = d.verify(d.t.read(d.HERE / path))
            d.t.need(rec["group"] == group and rec["python"].startswith("3." + tag[1:] + "."), path)
            info = {k: v["info"] for k, v in rec["cases"].items()}
            if first is None:
                first = info
                workload.append([group, len(info), *(f"{sum(v[m] for v in info.values()):,}"
                                                    for m in ("frames", "bytes"))])
            d.t.need(info == first, "different data or bytes across versions")
            for col, clock in ((1, "Full"), (0, "First")):
                values = d.costs(rec, col)
                for base, target in pairs:
                    a, b = (sum(r[n] for r in values.values()) for n in (base, target))
                    ratios = [r[base] / r[target] for r in values.values()]
                    summary.append([f"[{group} {rec['python']}]({path})", clock, base, target,
                                    ms(a), ms(b), f"{a/b:.3f}×", sum(v > 1 for v in ratios),
                                    ratios.count(1), sum(v < 1 for v in ratios),
                                    f"{min(ratios):.3f}×", f"{max(ratios):.3f}×"])
                if col:
                    details.append((group, rec["python"], values))
    table(["Group", "Streams", "Replies", "Bytes"], workload)
    table(["Source", "Clock", "Compare", "Method", "Compare ms", "Method ms", "Overall",
           "Wins", "Ties", "Losses", "Min", "Max"], summary)
    for group, version, values in details:
        print(f"## Full {group} on CPython {version}\n")
        labels = d.methods(group)
        table(["Stream", *labels, "Original / Combined"],
              [[key, *(ms(row[m]) for m in labels), f"{row['Original']/row['Combined']:.3f}×"]
               for key, row in values.items()])


if __name__ == "__main__":
    main()
