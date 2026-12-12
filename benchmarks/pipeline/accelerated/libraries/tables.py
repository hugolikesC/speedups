"""Rebuild comparable clock totals and keep excluded encodings visible."""
from statistics import median

import compare_libraries as c
from sequence_report import ms, table


def main():
    data = c.t.read(c.HERE / "py313.json")
    c.verify(data)
    print("# Fixed labels, ASCII and a final newline\n")
    print("Start with one tuple of labels and a sequence of complete value tuples. "
          "Finish with one immutable sorted array of pairs per call. Include preparation "
          "of each library's input. The [plan](PLAN.md) gives each library its best "
          "of four wrappers per stream, separately for the two clocks. Combined is "
          "the [previously selected writer](../next/CHOICE.md). This comparison does "
          "not time direct encoding of an ordinary dictionary.\n")
    print(f"The [recording](py313.json) used CPython {data['python']} on "
          f"{data['system']} {data['machine']}. Imports and builds are excluded. "
          "First includes creation and one reply. Full includes all replies and "
          "writer release. Times are sums of medians in milliseconds after one "
          "excluded pass. Ratios above one favor Combined. Each row compares "
          "only the streams with identical bytes on every frame.\n")
    aggregate, skipped, details = [], [], []
    for name, version in c.LIBRARIES.items():
        items = data["cases"][name]
        label = f"{name} {version}"
        for phase in c.GROUPS:
            for k, case in items.items():
                if not k.startswith(phase + "/") or case["excluded"] is None:
                    continue
                reason = case["excluded"]
                skipped.append([label, k, reason["frame"], reason["issue"]])
            for clock, column in (("Full", 1), ("First", 0)):
                rows = c.totals(items, phase, column)
                a, b = (sum(v[m] for v in rows.values()) for m in ("Best", "Picked"))
                ratios = [v["Best"] / v["Picked"] for v in rows.values()]
                aggregate.append([label, phase, clock, len(rows), ms(a), ms(b),
                                  f"{a/b:.3f}×", sum(x > 1 for x in ratios),
                                  f"{min(ratios):.3f}×", f"{median(ratios):.3f}×",
                                  f"{max(ratios):.3f}×"])
                if column:
                    details.append((name, phase, items, rows))
    table(["Library", "Set", "Clock", "Of 44", "Best wrapper", "Combined", "Overall",
           "Wins", "Min", "Middle", "Max"], aggregate)
    print("## Incompatible streams\n")
    print("Frame indices start at zero. These streams have no timing result "
          "for that library. Different output bytes can describe equivalent "
          "JSON values. This test requires the exact original bytes.\n")
    table(["Library", "Stream", "First frame", "Issue"], skipped)
    print("## Full times per stream\n")
    print("Zip builds sorted pairs each time. Same can reuse a complete reply. "
          "Rows rewrites reusable pairs. Changes updates individual cells. "
          "The order of the first two columns follows the input stream ID "
          "and the total number of output bytes.\n")
    for name, phase, items, rows in details:
        print(f"### {name} on {phase} streams\n")
        table(["Stream", "Bytes", *c.WRAPPERS, "Combined", "Best / Combined"],
              [[k.split("/", 1)[1], f"{items[k]['info']['bytes']:,}",
                *(ms(v[m]) for m in c.WRAPPERS), ms(v["Picked"]),
                f"{v['Best']/v['Picked']:.3f}×"] for k, v in rows.items()])


if __name__ == "__main__":
    main()
