"""Recompute edit feed tables and replay every recorded stream."""
from statistics import median

import trial as study
from sequence_report import table, ms


def main():
    choice = study.locked()["selected"]
    totals, counts, details = [], [], {}
    for filename in ("development.json", "test-313.json", "test-315.json"):
        data = study.verify(study.t.read(study.HERE / filename))
        tag = ("3.15." if "315" in filename else "3.13.")
        stage = filename.split("-")[0].split(".")[0]
        study.t.need(data["python"].startswith(tag) and data["implementation"] == "CPython"
                     and data["stage"] == stage, filename)
        timings, per = {}, []
        for key, case in sorted(data["cases"].items()):
            info = case["info"]
            rounds = case["rounds"][1:]
            study.t.need(len(rounds) == 8, key)
            times = {p: median(r["ns"][p] for r in rounds) for p in study.METHODS}
            times["Base"] = min(times["Direct"], times["Layout"])
            times["Diff"] = median(r["diff"] for r in rounds)
            timings[key] = times
            per.append([key, info["edits"], info["removals"], ms(times["Diff"]),
                        *(ms(times[p]) for p in study.METHODS),
                        f'{times["Base"]/times[choice]:.3f}×'])
        label = stage + " " + data["python"]
        details[label] = per
        sums = {p: sum(row[p] for row in timings.values()) for p in (*study.METHODS, "Base", "Diff")}
        name = f"[{label}]({filename})"
        totals.append([name, *(ms(sums[p]) for p in (*study.METHODS, "Base", "Diff"))])
        wins = sum(t[choice] < t["Base"] for t in timings.values())
        best = min(study.CANDIDATES, key=sums.get)
        counts.append([name, f'{sums["Base"]/sums[choice]:.3f}×', wins, len(per) - wins,
                       f'{sums["Assign"]/sums[choice]:.3f}×', best,
                       sum(v[choice] == min(v[p] for p in study.CANDIDATES) for v in timings.values())])
    print("# Returning every byte after an edit notification\n")
    print(f"The [development rule](PLAN.md) selected [{choice}](CHOICE.md). "
          "These cases were already used in the versioned comparison. The caller supplies "
          "all changes and removals, including a full first update. Values need no version "
          "identifiers. Direct sorts and rebuilds, Layout attempts to reuse the name order, "
          "and Assign issues fresh IDs on changed names and uses SnapshotEncoder. Assign "
          "copies changed containers, while Direct and Layout borrow already stable inputs. "
          "The candidates also have to handle [caller mutation](G/README.md).\n")
    print("## Sums of per-stream medians in milliseconds\n")
    print("Base uses the quicker of Direct and Layout separately per stream. Diff is a "
          "separate measurement of deriving edits from full version tables. It is excluded "
          "from all other clocks and does not apply to raw values without IDs. Each method "
          "includes fresh setup, applying all edits, all full replies and releasing the "
          "encoder. Each median uses eight balanced rounds after one excluded warm pass.\n")
    table(["Split and CPython", *study.METHODS, "Base", "Diff"], totals)
    print(f"A ratio above 1 favors {choice}. Best fixed picks one method in hindsight "
          "from B to F. Best count includes ties for the lowest candidate median.\n")
    table(["Split and CPython", "Base / " + choice, "Wins", "Losses or ties", "Assign / " + choice,
           "Best fixed", "Best count for " + choice], counts)
    for label, per in details.items():
        print("## " + label.capitalize() + "\n")
        table(["Stream", "Writes", "Removals", "Diff", *study.METHODS, "Base / " + choice], per)
    print("The [recording script](trial.py) uses the same input and output digests as the "
          "[original streams](../RESULTS.md) before deriving the feed. To verify every "
          "reply, run this report on Python 3.10 or newer. No fresh measurements are required.")


if __name__ == "__main__":
    main()
