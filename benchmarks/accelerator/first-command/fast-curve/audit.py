"""Verify job identities and timing schedules, then regenerate all comparison tables."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from measure import MODES, ROUTES, replay, schedule


def group(rows, family=None, n=None):
    return [times for spec, times in rows if (family is None or spec[0] == family)
            and (n is None or spec[2] == n)]


def total(rows, name):
    return sum(t[name] for t in rows)


def factor(rows, base, method):
    return total(rows, base) / total(rows, method)


def table_row(head, rows, base, method, unit):
    ratios = [t[base]/t[method] for t in rows]
    wins = sum(v>1 for v in ratios)
    ties = ratios.count(1)
    us = unit * len(rows)
    return (f"| {head} | {len(rows)} | {total(rows, base)/us:.3f} | {total(rows, method)/us:.3f} | "
            f"{factor(rows, base, method):.3f}× | {wins} | {ties} | {len(rows)-wins-ties} | "
            f"{min(ratios):.3f}× | {max(ratios):.3f}× |")


def pair(values):
    return " and ".join(f"{n:.3f}×" for n in values)


def report():
    dataset = {}
    for scope in MODES:
        if scope == "alloc":
            continue
        first, second = [replay(scope, turn) for turn in (1, 2)]
        assert first[0] == second[0] and [x for x, _ in first[1]] == [x for x, _ in second[1]]
        assert list(schedule(scope, 1)) == [(i, seq[::-1]) for i, seq in reversed(list(schedule(scope, 2)))]
        dataset[scope] = (first[1], second[1])
    library, allocations = replay("alloc", 1)
    assert library == replay("memory", 1)[0]
    gains = [factor(group(rows, "transfer"), "Original", "Both") for rows in dataset["memory"]]
    tiny = [factor(group(rows, "transfer", n), "Original", "Both") for rows in dataset["memory"]
            for n in (8, 200000, 10**15)]
    launches = [factor(group(rows), "Original", "Both") for rows in dataset["single"]]
    def batch(size, method):
        return [factor(group(rows, n=size), method, "Both") for rows in dataset["batch"]]
    checks = [min(gains)>=1.25, min(tiny)>=1.10, min(launches)>=1/1.1,
              min(batch(8, "Separate"))>=4, min(batch(32, "Separate"))>=16]
    decision = "met all" if all(checks) else "missed one or more of the"
    lines = [
        "# Faster input and exact arithmetic in Curve", "",
        "[Plan](PLAN.md) · [Method](README.md) · [Recordings](measurements) · [Rebuild this table](audit.py)", "",
        f"The combined method {decision} planned timing thresholds. On 72 transfer problems the original took {pair(gains)} as long from in-memory JSON. "
        f"Across 96 single commands the ratios were {pair(launches)}. Launching the original once per request took {pair(batch(32,'Separate'))} as long as one new batch of 32. "
        f"A single Python process handling the same batch took {pair(batch(32,'Python'))} as long.", "",
        "Time columns are the mean of individual job medians, except for the two consecutive executions of each new copy. Ratios divide the sum of baseline times by the sum of candidate times. "
        "Values above one, wins and losses all refer to the candidate. Both passes ran on one Apple Silicon Mac. Pass two reversed the job and method orders.", "",
        "## One call from a JSON slice", "",
        "Arithmetic replaces only the calculation. Reader replaces only decoding, validation and collecting decision boundaries. Both replaces both parts. "
        "The baseline is the 1.0.0 decoder and calculation. Each call starts from the same in-memory data and returns an exact integer. The clock excludes file I/O, process startup, formatting and checking the result.", "",
        "| Pass | Set | Positions | Candidate | Jobs | Original µs | Candidate µs | Ratio | Wins | Ties | Losses | Low | High |",
        "| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for turn, rows in enumerate(dataset["memory"], 1):
        for family in ("initial", "transfer", "boundary"):
            for n in ((None, 8, 200000, 10**15) if family == "transfer" else (None,)):
                part = group(rows, family, n)
                assert len(part) == (24 if n else 96 if family == "boundary" else 72)
                for name in ROUTES[1:]:
                    lines.append(table_row(f"{turn} | {family} | {n or 'All'} | {name}", part, "Original", name, 1000))
    lines.extend(["", "## Mean heap allocations per call", "",
                  "Go measured allocations separately with 12 calls per method and input after a warm-up call. These are allocation counts, independent of how many bytes each allocation requested.", "",
                  "| Set | Original | Arithmetic | Reader | Both |", "| --- | ---: | ---: | ---: | ---: |"])
    for family in ("initial", "transfer", "boundary"):
        part = group(allocations, family)
        lines.append(f"| {family} | " + " | ".join(f"{total(part, k)/len(part):.1f}" for k in ROUTES) + " |")
    lines.extend(["", "## One formula in a fresh process", "",
                  "Both programs read the same prepared file and print the total. The executable files had already run on this machine. "
                  "Small differences in startup times can exceed the arithmetic saved.", "",
                  "| Pass | Set | Jobs | Original ms | New ms | Ratio | Wins | Ties | Losses | Low | High |",
                  "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for turn, rows in enumerate(dataset["single"], 1):
        for name in (None, "Tiny", "Long", "New", "Huge"):
            part = group(rows, name)
            assert len(part) == (24 if name else 96)
            lines.append(table_row(f"{turn} | {name or 'All'}", part, "Original", "Both", 10**6))
    lines.extend(["", "## First and second launch at a new path", "",
                  "For each of 24 applications, copy the executable into an unused temporary path and run it twice in order on the same prepared 200,000-position input. "
                  "First and Again time only one invocation each. Total adds the measured local copy time to First. The operating system could already know the executable and retain file contents. "
                  "The copy was local. No download, installation, cache clearing or changes to platform protection were part of this test.", "",
                  "| Pass | Observation | Jobs | Original ms | New ms | Ratio | Wins | Ties | Losses | Low | High |",
                  "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for turn, rows in enumerate(dataset["copy"], 1):
        for label in ("First", "Again", "Total"):
            lines.append(table_row(f"{turn} | {label}", group(rows), "Original"+label, "Both"+label, 10**6))
    lines.extend(["", "## Several ready formulas", "",
                  "The candidate starts a single new process per batch. Separate launches 1.0.0 once for each distinct input. "
                  "Python calls the checked 0.28.0 function on the entire batch in one interpreter. The two batch programs read the same JSON lines. "
                  "Separate receives the individual files. No wait for incoming work is included.", "",
                  "| Pass | Requests | Baseline | Jobs | Baseline ms | Batch ms | Ratio | Wins | Ties | Losses | Low | High |",
                  "| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for turn, rows in enumerate(dataset["batch"], 1):
        for n in (8, 32):
            part = group(rows, n=n)
            assert len(part) == 24
            for method in ("Separate", "Python"):
                lines.append(table_row(f"{turn} | {n} | {method}", part, method, "Both", 10**6))
    lines.extend(["", "The timing runs checked 17,280 in-memory results and 19,392 printed answers across 8,448 child processes. "
                  "The latter comprise 1,920 single launches, 192 launches of copies and 6,336 launches in the batch experiment. "
                  "Python 3.13 and 3.15 controlled the passes. Inputs, installation, compilation and result checks were outside the timers. "
                  "The command times include process startup, input, formatting, output capture and exit."])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("report", "verify"))
    args = p.parse_args()
    if args.mode == "verify":
        assert report().encode() == (HERE / "RESULTS.md").read_bytes()
        print("Verified the function, allocation, individual, copy and batched observations")
    else:
        print(report(), end="")
