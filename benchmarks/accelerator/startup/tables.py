"""Regenerate the launch-to-reply and first-call tables from two recordings."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from driver import locked, read
from protocol import ARMS, CASES, MODES, need, twice, validate

CLOCKS = ("process", "call")


def grid(labels, rows):
    head = labels.split("|")
    for cells in (head, ["---"]*len(head), *rows):
        need(len(cells) == len(head), "table width")
        yield "| " + " | ".join(map(str, cells)) + " |"
    yield ""


def ms(t):
    return f"{t / 2e6:.5f}"


def us(t):
    return f"{t / 2000:.3f}"


def ratio(control, target):
    return f"{control / target:.4f}"


def by_case(record, mode):
    result = {name: [] for name in CASES}
    for block in record["blocks"]:
        spec = block["spec"]
        if spec["mode"] == mode:
            result[spec["case"]].append({x["arm"]: x for x in block["observations"]})
    need(all(len(rows) == 8 for rows in result.values()), "case count")
    return result


def stats(trials, clock):
    def value(obs):
        return obs["process"] if clock == "process" else obs["setup"] + obs["run"]

    pairs = [{arm: value(row[arm]) for arm in ARMS} for row in trials]
    med = {arm: twice(row[arm] for row in pairs) for arm in ARMS}
    gap = twice(abs(row["D"] - row["C"]) for row in pairs)
    wins = sum(row["M"] < row["D"] for row in pairs)
    ties = sum(row["M"] == row["D"] for row in pairs)
    return med, gap, wins, ties


def summary(record, mode, clock):
    totals = {a: 0 for a in ARMS}
    faster = both = wins = ties = 0
    for trials in by_case(record, mode).values():
        med, _, count, tied = stats(trials, clock)
        for arm in ARMS:
            totals[arm] += med[arm]
        faster += med["M"] < med["D"]
        both += med["M"] < min(med["D"], med["C"])
        wins += count
        ties += tied
    d, c, m, t = (totals[k] for k in ARMS)
    return [record["runtime"]["python"], mode, clock, ms(d), ms(c), ms(m), ms(t),
            ratio(d, m), ratio(t, m), faster, both, f"{wins}/{ties}/{8*len(CASES)-wins-ties}"]


def table(group, clock):
    unit, fmt = ("ms", ms) if clock == "process" else ("µs", us)
    heading = "Process launch to complete reply" if clock == "process" else "First call after import"
    yield "### " + heading
    yield ""
    yield f"All times in {unit}. The two rightmost time differences use the same unit."
    yield ""
    rows = []
    for name, trials in group.items():
        med, gap, wins, ties = stats(trials, clock)
        d, c, m, t = (med[k] for k in ARMS)
        rows.append([*CASES[name], fmt(d), fmt(c), fmt(m), fmt(t), ratio(d, m), ratio(t, m),
                     f"{wins}/{ties}/{8-wins-ties}", fmt(d-m), fmt(gap)])
    yield from grid("Task|Values|N|D|C|M|T|D/M|T/M|W/T/L|D − M|D–C gap", rows)


def parts(group):
    yield "### What the first reply includes"
    yield ""
    yield ("All times in ms. Read covers the held input. Import covers the explicit package import. "
           "T setup also includes any lazy imports, binding, reading training inputs and the full tune. "
           "T fit is the tuner's internal elapsed time within that setup. T run then executes the "
           "selected plan. M does all its decision making inside M run. Configured counts the T "
           "processes that chose the configured method over the supplied reference. "
           "Each column is a separate median, so the parts need not add up to the total.")
    yield ""
    rows = []
    for name, trials in group.items():
        times = [ms(twice(row[a][key] for row in trials)) for a, key in
                 (("D", "read"), ("M", "read"), ("T", "read"), ("M", "imports"),
                  ("T", "imports"), ("T", "setup"))]
        logs = [r["T"]["training"] for r in trials]
        times.append(ms(twice(t["elapsed"] for t in logs)))
        times.extend(ms(twice(r[a]["run"] for r in trials)) for a in "TM")
        rows.append([*CASES[name], *times, sum(t["choice"] == "configured" for t in logs)])
    yield from grid("Task|Values|N|D read|M read|T read|M import|T import|T setup|T fit|"
                    "T run|M run|Configured", rows)


def report(records, pin):
    need([validate(rec, pin) for rec in records] == ["3.13", "3.15"], "expect 3.13 then 3.15")
    a, b = records
    need(all(a["runtime"][k] == b["runtime"][k] for k in ("machine", "os")), "platform mismatch")
    yield "# Time to the first answer"
    yield ""
    yield ("D uses `tuple(map(fn, items))`. C repeats the identical direct call in another new "
           "process. M uses `map_once`. T creates the older stream planner, trains it using "
           "the direct function as the reference, then runs it on the same held batch. "
           "**D/M above one favors M against direct Python.** T/M compares the two package routes.")
    yield ""
    yield ("The [primary comparison](PLAN.md) is the **process** clock in **source** mode for each "
           "case. It includes startup, imports, reading the input, all setup, computation and a ready "
           "signal. The call clock starts after the explicit imports and input reading. It includes "
           "T setup. Both readings refer to the same invocation. Bytecode mode precompiles package "
           "sources before the experiment. Standard library and file system caches can be warm.")
    yield ""
    yield ("Each cell has eight observations on two synthetic inputs. D − M subtracts the two "
           "medians. Positive means M saved time. The D–C gap is the median absolute difference "
           "between paired direct calls. A change on this scale may reflect run-to-run noise. "
           "W/T/L counts M wins, ties and losses against D in paired trials before rounding. "
           "See [reproduction instructions](README.md) and the [source lock](sources.json).")
    yield ""
    yield "## Totals for one batch of each size, task and mix"
    yield ""
    yield ("Times in ms sum the 13 case medians. The largest jobs can dominate. M beats D and "
           "M beats both count cases with a strictly lower median than D or than both D and C, "
           "respectively. Each W/T/L column covers 104 pairs. No total predicts a production mix.")
    yield ""
    rows = [summary(record, mode, clock) for mode in MODES for clock in CLOCKS for record in records]
    yield from grid("Python|Package|Clock|D ms|C ms|M ms|T ms|D/M|T/M|M beats D|M beats both|W/T/L", rows)
    for mode in MODES:
        for rec in records:
            env = rec["runtime"]
            yield f"## {mode.capitalize()} on Python {env['python']} ({env['os']} {env['machine']})"
            yield ""
            group = by_case(rec, mode)
            for clock in CLOCKS:
                yield from table(group, clock)
            yield from parts(group)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", nargs="*", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    paths = args.records or [HERE/"py313.json", HERE/"py315.json"]
    need(len(paths) == 2, "supply two recording paths")
    data = "\n".join(report([read(path) for path in paths], locked())).encode("utf8")
    if args.out:
        with args.out.open("xb") as stream:
            stream.write(data)
    else:
        sys.stdout.buffer.write(data)


if __name__ == "__main__":
    main()
