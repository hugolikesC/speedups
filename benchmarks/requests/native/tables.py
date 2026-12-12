"""Compute comparisons for two checked extensions and count evaluation work separately."""
import trial as s
from sequence_report import ms, table


def main():
    print("# Checked queries with native change tracking\n")
    print("All inputs here are known from the [Python trial](../transfer/RESULTS.md). "
          "The [plan](PLAN.md) fixes the comparisons. New refers to the most recent "
          "eleven application designs, each with two seeds. Project covers two report "
          "types over one source history with two seeds. Previous covers six older "
          "families. The runtimes repeat the same data on one machine.\n")
    print("## Complete streams\n")
    print("Each pass starts with fresh construction, applies every edit and returns all "
          "ordered answers. Release is timed and replies are retained. Imports, building, "
          "loading and input generation are separate. Times are sums of stream medians "
          "in milliseconds over eight balanced rounds after a warmup. A ratio above "
          "one favors the method in the Method column. Min and max are individual "
          "stream ratios. Wins count strictly lower medians.\n")
    print("Masked tracks dependencies in C. NativeDirect discards all answers on any "
          "effective input change. Both check the public input and callback rules. "
          "Checked and Trusted are the two Python package modes. PythonDirect takes "
          "the fastest of Simple and Retained plus Slots where available per stream. "
          "Special uses the program's own solution or the better of Fresh and Edited "
          "on Project. Only general methods share the same supplied callback.\n")
    summary, builds, work, details = [], [], [], []
    known = {}
    for version in ("313", "315"):
        file = f"py{version}.json"
        record = s.verify(s.t.read(s.HERE / file))
        runtime = record["python"]
        s.t.need(runtime.startswith("3." + version[1:] + "."), file)
        link = f"[{runtime}]({file})"
        for name in s.NATIVE:
            b = record["builds"][name]
            builds.append([link, name, ms(b["build_ns"]), ms(b["load_ns"])])
        for group in s.GROUPS:
            rows = s.costs(record, group)
            items = record["groups"][group]
            detail = {k: case["info"] for k, case in items.items()}
            if group not in known:
                known[group] = detail
                totals = [sum(x[k] for x in detail.values()) for k in ("frames", "requests")]
                counts = [sum(x["calls"][m] for x in detail.values())
                          for m in ("Simple", "Trusted", "NativeDirect", "Masked")]
                work.append([group, *(f"{n:,}" for n in totals + counts),
                             f"{1-counts[-1]/counts[-2]:.1%}"])
            s.t.need(detail == known[group], "cross-runtime inputs and counts")
            details.append((runtime, group, rows))
            comparisons = ["Checked", "Trusted", "NativeDirect", "PythonDirect"]
            if group != "previous":
                comparisons.append("Special")
            for target in ("Masked", "NativeDirect"):
                for base in comparisons if target == "Masked" else ("Checked", "PythonDirect"):
                    a, b = (sum(v[m] for v in rows.values()) for m in (base, target))
                    ratios = [v[base] / v[target] for v in rows.values()]
                    summary.append([link, group, base, target, ms(a), ms(b), f"{a/b:.3f}×",
                                    sum(x > 1 for x in ratios), len(rows),
                                    f"{min(ratios):.3f}×", f"{max(ratios):.3f}×"])
    table(["CPython", "Group", "Compare", "Method", "Compare ms", "Method ms",
           "Overall", "Wins", "Streams", "Min", "Max"], summary)
    print("## Calculation calls outside timing\n")
    print("Counts, ordered answers and input digests agreed across both interpreters. "
          "The checked Python engine uses the same calls as Trusted. NativeDirect and "
          "Retained also agree. The last column compares Masked to NativeDirect. "
          "The custom solutions can compute directly and bypass these callbacks.\n")
    table(["Group", "Frames", "Answers", "Simple", "Trusted", "NativeDirect",
           "Masked", "Calls avoided"], work)
    print("## One-time costs in milliseconds\n")
    print("One fresh binary per method and runtime. These individual build and load "
          "observations include operating system costs. They can exceed all the steady "
          "state savings for a short job. A previously built binary can be reused.\n")
    table(["CPython", "Method", "Build", "First load"], builds)
    for runtime, group, rows in details:
        print(f"## {group.capitalize()} on CPython {runtime}\n")
        labels = s.methods(group)
        table(["Stream", *labels, "NativeDirect / Masked"],
              [[k, *(ms(v[m]) for m in labels), f"{v['NativeDirect']/v['Masked']:.3f}×"]
               for k, v in rows.items()])


if __name__ == "__main__":
    main()
