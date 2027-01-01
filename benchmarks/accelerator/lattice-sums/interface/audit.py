"""Recount validated paired calculations and verify the fresh launch results."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from time_call import replay, MODES, SIZES


def stats(data, mode, n):
    jobs = [(a,b) for (boundary,key,length),(a,b) in data.items() if boundary == mode and length == n]
    assert len(jobs) == 24
    factor = 1000 if mode == "call" else 1000000
    x,y = (mean(col)/factor for col in zip(*jobs))
    ratios = [a/b for a,b in jobs]
    wins = sum(a>b for a,b in jobs)
    ties = sum(a==b for a,b in jobs)
    return x,y,x/y,wins,ties,24-wins-ties,min(ratios),max(ratios)


def report():
    if not __debug__:
        raise RuntimeError("enable assertions")
    v1,h1,first = replay(1)
    v2,h2,second = replay(2)
    for name in ("paired/speedups/paired.py", "paired/speedups/rounded.py",
                 "paired/speedups/_paired.py", "paired/speedups/_quartic.py", "paired/speedups/__init__.py"):
        assert h1[name] == h2[name]
    data = first, second
    def ratios(mode, n):
        return tuple(stats(table, mode, n)[2] for table in data)
    a,b = ratios("call", 200000)
    c,d = ratios("empty", 200000)
    e,f = ratios("prepared", 200000)
    g,h = ratios("empty", 1000000)
    i,j = ratios("prepared", 1000000)
    assert min(a,b) >= 10 and min(c,d,e,f,g,h,i,j) >= 1.10
    assert all(stats(rows, "call", 8)[5] == 24 for rows in data)
    lines = [
        "# The first checked total for a charge selected by two schedules", "",
        "[Protocol](PLAN.md) · [Stored measurements](measurements) · [Timing code](time_call.py) · "
        "[Method comparison](../RESULTS.md)", "",
        "Across 24 applications with different rates at 200,000 positions, an ordinary loop took "
        f"{a:,.1f}× and {b:,.1f}× as long as the checked function in memory. From launch with an empty "
        f"bytecode directory the ratios were {c:.3f}× and {d:.3f}×. With prepared bytecode they were "
        f"{e:.3f}× and {f:.3f}×. At one million positions the launch ratios reached {g:.3f}× and {h:.3f}× "
        f"with empty bytecode and {i:.3f}× and {j:.3f}× with prepared bytecode.", "",
        "Both longer lengths met the rule for a launch recommendation on this mix. Individual jobs can still "
        "lose. At eight positions the ordinary loop won all 24 in-memory comparisons in each pass. "
        "A specialized shortcut is a stronger control than a loop. The [earlier study](../RESULTS.md) "
        "shows that the application specialists still had an advantage in the calculation itself.", "",
        "## Details", "",
        f"The same Apple Silicon Mac ran CPython {v1} and then {v2}. The second pass reversed both job and "
        "method order. Each row shows means of 24 medians. Calls use seven pairs, launches three. Ratios "
        "above one favor the checked public method. Low and high give individual ratios. Each method "
        "received the same input values, with no prior answers or saved plans.", "",
        "| Pass | Boundary | Positions | Loop | Paired | Ratio | Wins / ties / losses | Low | High |",
        "| ---: | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: |"]
    for turn, rows in enumerate(data, 1):
        for mode in MODES:
            for n in SIZES:
                x,y,r,w,t,l,lo,hi = stats(rows,mode,n)
                units = "µs" if mode == "call" else "ms"
                lines.append(f"| {turn} | {mode} {units} | {n:,} | {x:,.3f} | {y:,.3f} | {r:,.3f}× | "
                             f"{w} / {t} / {l} | {lo:,.3f}× | {hi:,.3f}× |")
    lines += [
        "", "## What was included", "",
        "The 2,016 timed calls included all public input checks. The 1,728 timed processes read JSON from "
        "standard input. The clock included launch, imports, reading, decoding, the complete calculation, "
        "formatting, output capture and exit. All answers matched an independent reference. The typed "
        "method converted the arrays to tuples, then checked both lines, the comparison, length and weights. "
        "The control included only the application loop and the helpers it used. It could use the decoded "
        "arrays directly, with no additional validation.", "",
        "Both launch settings disable writes. One starts with an empty bytecode directory. The other starts "
        "with bytecode prepared before the clock. Neither clears the system file cache. Installation and "
        "input generation are excluded. Only three pairs per launch job were recorded. A small difference "
        "should be treated cautiously.", "", "## Reproduction", "",
        "From this folder, verify the public method on the full set of 14,148 examples and reconstruct the "
        "published table. Use separate paths for new measurements.", "",
        "```sh", "python3 -IBS -bb check.py", "python3 -IBS -bb audit.py verify", 'work=$(mktemp -d)',
        'python3.13 -IBS -bb time_call.py --turn 1 --dest "$work/one.jsonl"',
        'python3.15 -IBS -bb time_call.py --turn 2 --dest "$work/two.jsonl"', "```"]
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=("report","verify"))
    opts = ap.parse_args()
    text = report()
    if opts.action == "report":
        print(text,end="")
    else:
        assert text.encode("utf-8") == (HERE/"RESULTS.md").read_bytes()
        print("Verified 2,016 calls and 1,728 launches")
