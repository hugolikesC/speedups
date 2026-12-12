"""Regenerate the package comparison from verified original and packaged sources."""
from statistics import median

import compare
from compare import METHODS, t
from sequence_report import table, ms

CHECK = ("Checked", "Trusted", "Graph", "GraphTrust")


def rows(record, index):
    result = {}
    for name, case in record["cases"].items():
        rounds = case["rounds"][1:]
        t.need(len(rounds) == 8, name)
        times = {m: median(r["ns"][m][index] for r in rounds) for m in METHODS}
        times["Direct"] = min(times[m] for m in ("Original", "Fast", "Whole"))
        result[name] = times
    return result


def main():
    costs, counts, details = [], [], {}
    for tag in ("313", "315"):
        path = "py" + tag + ".json"
        data = compare.verify(t.read(compare.HERE / path))
        version = data["python"]
        t.need(data["implementation"] == "CPython" and version.startswith("3." + tag[1:] + "."), tag)
        for i, kind in ((1, "Full"), (0, "First")):
            times = rows(data, i)
            if i:
                details[version] = times
            methods = (*METHODS, "Direct")
            totals = {m: sum(r[m] for r in times.values()) for m in methods}
            costs.append([f"[{version}]({path})", kind, *(ms(totals[m]) for m in methods)])
            for method in ("Fragments", *CHECK):
                ratios = [r["Direct"]/r[method] for r in times.values()]
                wins = sum(x > 1 for x in ratios)
                counts.append([version, kind, method, f'{totals["Direct"]/totals[method]:.3f}×',
                               wins, len(ratios)-wins, f"{min(ratios):.2f}×",
                               f"{median(ratios):.2f}×", f"{max(ratios):.2f}×"])
    print("# Using the public writer and graph interfaces in 11 applications\n")
    print("The [plan](PLAN.md) defines all eight methods. Each clock includes setup and "
          "the actual first response. Full also includes subsequent replies and releasing "
          "the engine. Every reply stays available through the end. Inputs and the "
          "calculation plan already exist. Each stream contributes its median time from "
          "eight counterbalanced rounds after one excluded warm pass. All costs are "
          "milliseconds. The inputs are familiar from the [matched comparison](../RESULTS.md).\n")
    print("## Sum of 22 stream medians\n")
    print("Direct takes the minimum of Original, Fast and Whole for each stream and "
          "window in hindsight. Fragments is the earlier research writer. Checked and "
          "Trusted use the hand-written calculator with FixedRows. Graph and GraphTrust "
          "replace the calculator with EditGraph using already indexed inputs. "
          "Only Trusted and GraphTrust skip validation of output scalars in FixedRows.\n")
    table(["CPython", "Window", *methods], costs)
    print("## Relative to the fastest direct method per stream\n")
    print("Overall divides the summed direct cost by the method’s summed cost. A ratio "
          "above one favors the listed method. Wins require a strictly smaller median. "
          "Min, middle and max describe individual ratios across the 22 streams.\n")
    table(["CPython", "Window", "Method", "Overall", "Wins", "Losses or ties",
           "Min", "Middle", "Max"], counts)
    for version, entries in details.items():
        print(f"## Complete streams on CPython {version}\n")
        table(["Program and seed", *METHODS, "Direct / Checked", "Direct / Trusted"],
              [[f"[{k}](../{k[0]}/README.md)", *(ms(r[m]) for m in METHODS),
                f'{r["Direct"]/r["Checked"]:.2f}×', f'{r["Direct"]/r["Trusted"]:.2f}×']
               for k, r in sorted(entries.items())])
    print("The [individual trials](compare.py) retain ordering, clocks and answer hashes. "
          "Running this report replays every program for equality, without new timings. "
          "The [checked interface](../../../docs/fixed.md) accepts a tuple of strings, "
          "integers or null values in a fixed order. Choose a fresh writer when labels change.")


if __name__ == "__main__":
    main()
