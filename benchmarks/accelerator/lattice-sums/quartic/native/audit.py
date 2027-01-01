"""Rank native fourth-degree sums on the first group and inspect the second group."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from measure import replay, SHAPES, GROUPS, NAMES, BLOCKS


def sample(rows,method,group="transfer",shape=None):
    return [r[method] for (g,s,i),r in rows.items() if g==group and (not shape or s==shape)]


def report():
    if not __debug__:
        raise RuntimeError("enable assertions")
    header,a = replay(1)
    next_header,b = replay(2)
    assert header == dict(next_header,turn=1)
    names = header["methods"]
    rank = sorted(names,key=lambda k:sum(sample(a,k,"initial")))
    first,second = rank[:2]
    x,y = (mean(sample(rows,first))/1000 for rows in (a,b))
    r,s = (mean(sample(rows,second))/mean(sample(rows,first)) for rows in (a,b))
    calls = len(names)*len(GROUPS)*96*BLOCKS*2
    lines = [
        "# Native fourth-degree totals for schedule and grid boundaries", "",
        "[Plan](PLAN.md) · [Methods](solvers) · [Input generators](corpus.py) · "
        "[Verification and timing](measure.py) · [Recorded blocks](measurements)", "",
        f"[{first}](solvers/fourth_{first}.go) had the lowest total of the 96 initial medians in pass one. "
        f"On 96 additional inputs it averaged {x:.3f} and {y:.3f} µs per calculation. "
        f"The runner-up on the initial inputs, [{second}](solvers/fourth_{second}.go), took "
        f"{r:.3f}× and {s:.3f}× as long on the additional inputs.", "",
        "The inputs are already typed. The clock covers computing the exact polynomial sum, including "
        "any setup by the method. It excludes launching a command, reading JSON and comparing the output. "
        "There is no stored answer, saved plan or persistent worker process available to the caller.", "",
        "## Comparison by shape", "",
        "Each row averages 16 additional per-input medians over seven shuffled blocks. The second pass "
        "reverses the problem and method orders. Ratios above one favor the selected routine. "
        "Wins refer to individual medians for that routine against the first runner-up.", "",
        "| Pass | Shape | Selected µs | Runner-up µs | Ratio | Wins / ties / losses |",
        "| ---: | --- | ---: | ---: | ---: | --- |"]
    for turn,rows in enumerate((a,b),1):
        for name in SHAPES:
            p,q = (sample(rows,k,shape=name) for k in (first,second))
            wins = sum(u<v for u,v in zip(p,q))
            ties = sum(u==v for u,v in zip(p,q))
            lines.append(f"| {turn} | {name} | {mean(p)/1000:.3f} | {mean(q)/1000:.3f} | "
                         f"{sum(q)/sum(p):.3f}× | {wins} / {ties} / {16-wins-ties} |")
    lines += ["", "## Full ordering", "",
              "Each cell is a mean of 96 per-problem medians, in microseconds. Only the first time "
              "column determined the order.", "",
              "| Method | Initial first | Initial second | Other first | Other second |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for key in rank:
        row = " | ".join(f"{mean(sample(data,key,group))/1000:.3f}" for group in GROUPS for data in (a,b))
        lines.append(f"| [{key}](solvers/fourth_{key}.go) | {row} |")
    lines += ["","## Evidence and replay", "",
              "The checks covered 779 signed examples and all 192 timing inputs for each candidate. "
              "They used short direct sums, residue progressions and an independent interpolation "
              "calculation. They also examined inputs after the call and the earlier result after "
              "a later calculation with shared zero coefficients.", "",
              f"Of {len(NAMES)} methods, {len(names)} passed. The two timing passes checked {calls:,} "
              "answers on one Apple Silicon Mac, with the Go scheduler limited to one logical processor. "
              "Close results can change order across runs or machines.", ""]
    for name,why in header["errors"].items():
        lines += [f"- [{name}](solvers/fourth_{name}.go) first failed at {why}."]
    lines += ["", "Build from this directory using local Go and Python installations. The audit replays "
              "stored times without a Go toolchain. Use separate paths for new measurements.", "",
              "~~~sh", "python3 -IBS -bb audit.py verify", 'work=$(mktemp -d)',
              'CGO_ENABLED=0 go build -buildvcs=false -trimpath -o "$work/fourth" solvers/*.go',
              'python3 -IBS -bb measure.py "$work/fourth"',
              'python3 -IBS -bb measure.py "$work/fourth" --turn 1 --dest "$work/first.jsonl"',
              'python3 -IBS -bb measure.py "$work/fourth" --turn 2 --dest "$work/second.jsonl"', "~~~"]
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("report","verify"))
    args = ap.parse_args()
    page = report()
    if args.action=="report":
        print(page,end="")
    else:
        assert (HERE/"RESULTS.md").read_bytes()==page.encode("utf-8")
        print("Verified native fourth-degree records")
