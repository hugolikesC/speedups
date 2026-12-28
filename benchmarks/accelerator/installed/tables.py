"""Render the installed-wheel study from canonical records and its source lock."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver
import protocol as p

CLOCKS = {"process": "Launch to reply", "total": "Import to reply"}


def paired(record, panel, case):
    return [{obs["arm"]: obs for obs in block["observations"]} for block in record["blocks"]
            if block["spec"]["case"] == case and block["spec"]["panel"] == panel]


def median(rows, arm, clock):
    return p.twice(row[arm][clock] for row in rows)


def cell(rows, clock):
    d, c, portable, native = (median(rows, arm, clock) for arm in p.ARMS)
    offsets = [row["D"][clock]-row["N"][clock] for row in rows]
    outcomes = [sum(v > 0 for v in offsets), offsets.count(0), sum(v < 0 for v in offsets)]
    gap = p.twice(abs(row["D"][clock]-row["C"][clock]) for row in rows)
    return d, c, portable, native, outcomes, gap


def crossings(series):
    first = next((n for n, d, c, native in series if native < d), None)
    losses = [n for n, d, c, native in series if first and n > first and native >= d]
    sustained = None
    for n, d, c, native in reversed(series):
        if native >= min(d, c):
            break
        sustained = n
    return first, sustained, losses


def ms(twice_ns):
    return f"{twice_ns / 2_000_000:.5f}"


def ratio(x, y):
    return f"{x / y:.4f}"


def row(*values):
    return "| " + " | ".join(map(str, values)) + " |"


def header(*columns):
    return [row(*columns), row(*(["---"]*len(columns)))]


def render(pin, records):
    p.need(set(records) == set(p.PYTHONS), "both records required")
    output = [
        "# First reply from an installed wheel", "",
        "D is the direct application. C runs that same code in another process. "
        "P is portable. N loads the bundled native code. The [plan](PLAN.md) specifies "
        "the applications, orders and clock boundaries. Each cell uses eight paired "
        "blocks from two input seeds. All reported durations are medians in milliseconds.", "",
        "The primary comparison runs from just before Python launches to receipt of the "
        "ready signal. Import to reply covers only work after input preparation in the same "
        "fresh process. Both clocks stop before checking the retained answer. Wheel installation "
        "and Python bytecode compilation are outside both clocks. Filesystem caches may be warm.", "",
        f"Source revision `{pin['revision']}`. Study digest `{p.mark(pin)}`.", "",
    ]
    for py in p.PYTHONS:
        env = records[py]["runtime"]
        output.extend([f"- CPython {env['python']} on macOS {env['macos']} arm64, wheel "
                       f"`{pin['wheels'][py]['filename']}`, SHA-256 `{env['wheel']}`."])
    output += [
        "", "## Observed crossings", "",
        "The first column of sizes uses the first N median below D. The next requires N "
        "below both D and C there and at every larger tested size. Later ties or losses list "
        "all tested sizes after the first win where N did not beat D. A win only at the "
        "largest size has no later confirmation. These are observed points on a sparse grid. "
        "A difference near the typical direct-control gap is weak evidence.", "",
    ] + header("Python", "Clock", "Task", "Mix", "First N < D", "Both through end", "Later ties or losses")
    details = []
    for py in p.PYTHONS:
        record = records[py]
        version = record["runtime"]["python"]
        for clock, title in CLOCKS.items():
            details.extend(["", f"### CPython {version} · {title}", ""])
            details += header("Task", "Mix", "Items", "D", "C", "P", "N", "D/N", "P/N",
                              "D/P", "N W/T/L", "D–C gap")
            for kind in ("labels", "shipping"):
                for mix in ("repeat", "unique"):
                    series = []
                    for case, (task, setting, n) in p.CASES.items():
                        if task != kind or setting != mix:
                            continue
                        rows = paired(record, "main", case)
                        d, c, port, native, outcomes, gap = cell(rows, clock)
                        series.append((n, d, c, native))
                        details.append(row(task, mix, n, ms(d), ms(c), ms(port), ms(native),
                                           ratio(d, native), ratio(port, native), ratio(d, port),
                                           "/".join(map(str, outcomes)), ms(gap)))
                    first, end, later = crossings(series)
                    output.append(row(version, title, kind, mix, first or "—", end or "—",
                                      ", ".join(map(str, later)) or "—"))
    output += [
        "", "## Local build or prebuilt code", "",
        "Four fresh pairs per interpreter serve the same 16,384-item repeated shipping workload. "
        "L compiles the installed C source locally and loads it before serving the job. N uses "
        "the installed extension. Build time is included in both L clocks. The stage medians "
        "need not sum to the total median. No recurring compile cost is assumed.", "",
    ] + header("Python", "L build", "L import to reply", "N import to reply", "L launch", "N launch", "L/N launch")
    for py in p.PYTHONS:
        record = records[py]
        rows = paired(record, "build", p.LOCAL)
        local, packaged = (median(rows, arm, "process") for arm in "LN")
        output.append(row(record["runtime"]["python"], ms(median(rows, "L", "build")),
                          ms(median(rows, "L", "total")), ms(median(rows, "N", "total")),
                          ms(local), ms(packaged), ratio(local, packaged)))
    output += [
        "", "## All main cases", "",
        "Ratios divide the unrounded medians. Values above one favor the denominator. "
        "W/T/L counts N wins, ties and losses against D within paired blocks. D–C gap is the "
        "median absolute difference between direct controls within a block. C is never substituted "
        "for D. Unique shipping also changes all zone rates between frames, so the effect of "
        "repetition alone cannot be inferred. No outliers were removed.",
    ]
    return "\n".join(output + details) + "\n"


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("records", type=Path, nargs=2)
    cli.add_argument("--out", type=Path, metavar="NEW")
    args = cli.parse_args()
    pin = driver.locked()
    records = driver.verify(pin, args.records)
    report = render(pin, records)
    if args.out:
        with args.out.open("xb") as f:
            f.write(report.encode("utf8"))
    else:
        print(report, end="")


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    except Exception as exc:
        raise SystemExit("Report stopped due to " + type(exc).__name__) from None
