"""Check public directory histories and derive the timing and work tables offline."""
import trial
from sequence_report import ms, summarize, table


def main():
    totals, times, costs = [], [], []
    chosen = trial.t.locked(trial.compare)["selected"]
    methods = [*trial.compare.DIRECT, *trial.t.CANDIDATES]
    for tag in ("313", "315"):
        path = "py" + tag + ".json"
        data = trial.verify(trial.t.read(trial.HERE / path))
        trial.t.need(data["implementation"] == "CPython"
                     and data["python"].startswith("3." + tag[1:] + "."), "runtime")
        s = summarize(trial.compare, data, chosen)
        label = f'[{data["python"]}]({path})'
        total, direct, a = s["selected"], s["direct_total"], s["totals"]["A"]
        totals.append([label, ms(direct), ms(a), ms(total), f"{direct/total:.3f}×",
                       f"{a/total:.3f}×", s["wins"], s["winA"], s["fixed"]])
        for name in trial.PROJECTS:
            desc = data["python"] + " " + name
            case = data["cases"][name]
            v = s["rows"][name]
            best = min(trial.t.CANDIDATES, key=v.get)
            times.append([desc, *(ms(v[p]) for p in methods), best,
                          f'{s["direct"][name]/v[chosen]:.3f}×', f'{v["A"]/v[chosen]:.3f}×'])
            info = case["info"]
            fields = [info[k] for k in ("inputs", "nodes", "targets", "writes", "edit_bytes")]
            fields.extend(info["calls"][k] for k in ("Reachable", "A", chosen))
            costs.append([desc, *(f"{x:,}" for x in fields), ms(case["build_ns"])])
    print("# Recomputing file catalogs over 16 revisions\n")
    print(f"These are the four familiar [catalog inputs](README.md). The [selection](../CHOICE.md) "
          f"keeps {chosen} for every input. Timings use milliseconds. Each median uses eight "
          "balanced full runs after one excluded warmup. They include engine construction, "
          "the first and all later answers, and engine release. Preparing inputs and checking "
          "answers are outside the clock. Each direct time takes the faster of Full and "
          "Reachable for that specific history. A ratio above one favors the chosen engine.\n")
    print("## Sums of four medians\n")
    table(["CPython", "Direct", "A", chosen, "Direct / " + chosen, "A / " + chosen,
           "Wins over direct", "Wins over A", "Best fixed"], totals)
    print("## Per project\n")
    table(["CPython and history", *methods, "Best of A–F", "Direct / " + chosen, "A / " + chosen], times)
    print("## Work and input preparation\n")
    print("Build is a single separate interval including Git, constructing inputs and an "
          "independent full check for every snapshot. It describes the fixture builder. "
          "It overstates some work a production pipeline can omit. Writes and edit bytes "
          "describe the supplied replacements. Call counts are independent of the timings.\n")
    table(["CPython and history", "Inputs", "Nodes", "Targets", "Writes", "Edit bytes",
           "Reachable calls", "A calls", chosen + " calls", "Build ms"], costs)
    print("See the [plan](PLAN.md) for the clock boundaries and offline replay. These "
          "comparisons apply to prepared inputs. Timings of complete Git sessions appear "
          "in the [live study](../../../labs/history/live/RESULTS.md).")


if __name__ == "__main__":
    main()
