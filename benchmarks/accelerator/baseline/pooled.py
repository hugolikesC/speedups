"""Secondary calculation on published timings. No calibration or live execution."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tables import ARMS, ORDERS, grid, interval, medians, ms, need, report, runner


def rows(records, section):
    for rec in records:
        group = rec[section]
        for pair, order in enumerate(ORDERS):
            jobs = []
            setup = 0
            for results in group["rows"].values():
                entry = results[pair]
                fit = entry["fits"]["baseline"]
                # Costs use doubled ns so no half-nanosecond median is rounded.
                setup += 2 * sum(fit[k] for k in ("bind", "generate", "tune"))
                jobs.extend(map(medians, entry["held"]))
            h, o, b = (sum(job[arm] for job in jobs) for arm in ARMS)
            wins = sum(job["baseline"] < job["hand"] for job in jobs)
            charge = 0 if section == "portable" else 2 * (group["build"] + group["load"])
            yield [rec["runtime"]["python"], "OB" if order[0] == "original" else "BO",
                   len(jobs), ms(h/2), ms(o/2), ms(b/2), wins,
                   f"{100*(h-b)/h:.2f}%", f"{100*(o-b)/o:.2f}%", ms(setup/2),
                   interval(h, b, setup), interval(h, b, setup+charge)]


def render():
    records = [runner.read(HERE / f"py{v}.json") for v in (313, 315)]
    need("\n".join(report(records, runner.locked())) == (HERE / "RESULTS.md").read_text(),
         "paired report differs from the published records")
    yield "# How long would the whole mix take to repay setup?"
    yield ""
    yield ("This secondary calculation uses the [published measurements](RESULTS.md). "
           "The [registered plan](PLAN.md) gives each application its own comparison. "
           "Here one cycle runs all four jobs for each application in a section. "
           "Repeating that mix is a projection. We did not time hundreds of cycles.")
    yield ""
    yield ("H calls the existing function. O uses the original planner. B gives the planner "
           "that same function as its reference. OB and BO reverse the training order on "
           "the same jobs. The rows share inputs and one machine.")
    yield ""
    yield ("The first three times sum job medians **after setup**. B wins counts jobs where "
           "B took less time than H. Savings divide the time saved by the time of the named "
           "comparator. B setup includes binding, preparing training inputs and tuning once "
           "for each application. H has no setup charge.")
    yield ""
    for section, label in (("portable", "Portable Python"), ("native", "Native integer subset")):
        yield "## " + label
        yield ""
        yield from grid("Python|Order|Jobs|H ms|O ms|B ms|B wins|Saved vs H|Saved vs O|"
                        "B setup ms|Cycles|With build and load", list(rows(records, section)))
    yield ("Cycles gives the minimum repetitions for B to match or beat H, assuming unchanged "
           "costs. Divide B setup by the difference H − B per cycle and round up using unrounded "
           "medians. The last column includes one shared native build and load where applicable. "
           "Neither column includes interpreter startup. A single application can still lose "
           "forever. See the [individual comparisons](RESULTS.md) before deciding what to run.")
    yield ""
    yield "Recreate this page with `python3 -I -B -S pooled.py` in this directory."
    yield ""


if __name__ == "__main__":
    sys.stdout.write("\n".join(render()))
