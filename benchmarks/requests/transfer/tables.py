"""Compare the selected nested engine to stronger general and specialist alternatives."""
from statistics import median

import measure as s
from sequence_report import ms, table


def main():
    print("# Costs of reuse and validation on nested requests\n")
    print("The [plan](PLAN.md) adds two [stronger general methods](README.md) "
          "after the [first comparison](../RESULTS.md). Previous repeats the old "
          "test. Project uses two reports over one [source history](../project/README.md). "
          "New adds eleven synthetic applications with two seeds each. Treat the two "
          "runtimes and seeds as repeats of the same application families.\n")
    print("## Complete streams in milliseconds\n")
    print("Direct takes the lowest median per stream from Memo, Slots, Simple and "
          "Retained, omitting Memo for Project. Special uses each new program's "
          "custom calculation or the faster of Fresh and Edited in Project. "
          "Trusted and Checked are the same [packaged algorithm](../../../docs/nested.md) "
          "with and without the caller assuming batch and callback validation. F "
          "is the earlier experimental implementation. Inputs and edit lists are "
          "supplied. The clock covers construction through release, retaining all "
          "ordered replies. One warmup precedes eight measured rounds. Overall divides "
          "the sum for the comparison by the sum for the method. Wins require a "
          "strictly lower median. Min, middle and max describe individual ratios.\n")
    aggregate, calls, detail = [], [], []
    for group in s.GROUPS:
        first = None
        for tag in ("313", "315"):
            path = f"{group}-{tag}.json"
            d = s.verify(s.t.read(s.HERE / path))
            s.t.need(d["group"] == group and d["python"].startswith("3." + tag[1:] + ".")
                     and d["implementation"] == "CPython", path)
            rows = s.costs(d)
            info = {k: case["info"] for k, case in d["cases"].items()}
            if first is None:
                first = info
                totals = [sum(i[key] for i in info.values()) for key in ("frames", "requests", "writes")]
                counts = [sum(i["calls"][m] for i in info.values()) for m in ("Simple", "Retained", "F")]
                calls.append([group, len(info), *(f"{x:,}" for x in totals + counts)])
            s.t.need(info == first, "cross-version workload")
            title = f"[{group} {d['python']}]({path})"
            detail.append((group, d["python"], rows))
            for base in (("Direct",) if group == "previous" else ("Direct", "Special")):
                for method in ("F", "Trusted", "Checked"):
                    a, b = (sum(v[m] for v in rows.values()) for m in (base, method))
                    ratios = [v[base] / v[method] for v in rows.values()]
                    aggregate.append([title, base, method, ms(a), ms(b), f"{a/b:.3f}×",
                                      sum(x > 1 for x in ratios), len(rows),
                                      f"{min(ratios):.3f}×", f"{median(ratios):.3f}×",
                                      f"{max(ratios):.3f}×"])
    table(["Recording", "Compare", "Method", "Compare ms", "Method ms", "Overall",
           "Wins", "Streams", "Min", "Middle", "Max"], aggregate)
    print("## Work recorded outside the clock\n")
    print("The final three columns count executions of the supplied calculation. "
          "F, Trusted and Checked make equal numbers of calls. A specialist may do "
          "its own arithmetic without calling that function. The two versions "
          "agree on the counts and all input and answer fingerprints.\n")
    table(["Group", "Streams", "Frames", "Requests", "Edits", "Simple", "Retained", "F"], calls)
    for group, runtime, rows in detail:
        print(f"## {group.capitalize()} on CPython {runtime}\n")
        cols = [*s.facts(group)[3], "Direct"]
        table(["Stream", *cols, "Direct / Trusted"],
              [[k, *(ms(v[m]) for m in cols), f"{v['Direct']/v['Trusted']:.3f}×"]
               for k, v in rows.items()])


if __name__ == "__main__":
    main()
