"""Rebuild first-call performance for the common formula interface."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from time_call import replay, MODES, SIZES

ROUTES = ("rate","rounded","paired","grid")


def stats(rows,mode,size,control,route=None):
    values = [v for (m,k,s,r),v in rows.items() if m==mode and s==size and (not route or r==route)]
    assert len(values)==(6 if route else 24)
    x,y = ([r[k] for r in values] for k in (control,"public"))
    d = 1000 if mode == "call" else 10**6
    rs = [a/b for a,b in zip(x,y)]
    w,t = sum(r>1 for r in rs),rs.count(1)
    return mean(x)/d,mean(y)/d,sum(x)/sum(y),w,t,len(rs)-w-t,min(rs),max(rs)


def report():
    if not __debug__:
        raise RuntimeError("enable assertions")
    v1,h1,a = replay(1)
    v2,h2,b = replay(2)
    for key in h1:
        if key.startswith("formula/"):
            assert h1[key]==h2[key]
    passes = (a,b)
    def ratios(size,control,modes):
        return [stats(data,mode,size,control)[2] for mode in modes for data in passes]
    m,n = ratios("medium","loop",("call",))
    assert min(m,n)>=10
    f,g = ratios("medium","reference",("call",))
    x,y = ratios("medium","ready",("call",))
    lines = [
        "# Four kinds of sums through one entry point", "",
        "[Protocol](PLAN.md) · [Reader selection](../RESULTS.md) · [Timing code](time_call.py) · "
        "[Measurements](measurements)", "",
        "The middle mix contains 18 one-dimensional sums of 200,000 terms and six grids of 640 × 480. "
        f"With the interpreter running, the ordinary loops took {m:,.1f}× and {n:,.1f}× as long "
        f"as the public formula function. Using the original syntax-tree reader with the same arithmetic "
        f"took {f:.3f}× and {g:.3f}× as long. The public method itself took {1/x:.2f}× and {1/y:.2f}× as long "
        "as arithmetic that already had the complete request.", "",
        "## Launch through exit", "",
        "A ratio above one favors the public function. A recommendation requires at least 1.10× across "
        "the whole mix in each of four launch settings. Individual jobs can still lose.", "",
        "| Size | Control | Empty first | Empty second | Prepared first | Prepared second | Meets rule |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- |"]
    for size in SIZES:
        for control in ("loop","reference"):
            rs = ratios(size,control,("empty","prepared"))
            cells = " | ".join(f"{v:.3f}×" for v in rs)
            recommendation = "Yes" if min(rs)>=1.10 else "No"
            lines.append(f"| {size} | {control} | {cells} | {recommendation} |")
    lines += [
        "", "## The inputs", "",
        "The small mix uses eight terms or a 3 × 4 grid. The middle mix uses 200,000 terms or "
        "a 640 × 480 grid. The large mix uses a million terms or a 1,600 × 1,200 grid. Every mix "
        "includes six applications per calculation. The [additional applications](../transfer) "
        "include both the integer parameters and ordinary loops. The reference reads the formula "
        "through Python's syntax tree. The ready control receives coefficients and a selected route "
        "without reading or validation. This last control is measured in memory only.", "",
        "The 4,032 timed calls include the public function's input checks and any fallback. The 2,592 "
        "separate interpreter launches include imports, reading identical JSON, decoding, printing one "
        "integer and capturing the output. The ordinary loop ignores the formula and uses the parameters "
        "directly. All answers matched independent arithmetic. The [additional tests](check.py) cover "
        "both valid and rejected expressions.", "",
        f"Pass one used CPython {v1} on an Apple Silicon Mac. Pass two used {v2} on the same machine, "
        "reversing job and method orders. Installation, preparing bytecode, generating inputs and checking "
        "outputs are outside the clocks. Bytecode writes were disabled. System files could remain cached.", "",
        "## Mix totals", "",
        "The times are means of 24 per-job medians over seven blocks for calls and three for launches. "
        "Wins and losses refer to the public function. Low and high are individual ratios.", "",
        "| Pass | Boundary | Size | Control | Control time | Public time | Ratio | Wins / ties / losses | Low | High |",
        "| ---: | --- | --- | --- | ---: | ---: | ---: | --- | ---: | ---: |"]
    for turn,rows in enumerate(passes,1):
        for mode in MODES:
            controls = ("loop","reference","ready") if mode=="call" else ("loop","reference")
            unit = "µs" if mode=="call" else "ms"
            for size in SIZES:
                for ref in controls:
                    x,y,r,w,t,l,lo,hi = stats(rows,mode,size,ref)
                    lines.append(f"| {turn} | {mode} {unit} | {size} | {ref} | {x:,.3f} | {y:,.3f} | "
                                 f"{r:.3f}× | {w} / {t} / {l} | {lo:.3f}× | {hi:.3f}× |")
    lines += [
        "","## By calculation", "",
        "Within each six-application group, each cell compares the control's total with the time "
        "for the public function. The two numbers give pass one and pass two. Use these small groups "
        "to interpret the mix, with caution about close results.", "",
        "| Size | Control | Boundary | Rates | Rounded | Paired | Grid |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: |"]
    for size in SIZES:
        for ref in ("loop","reference","ready"):
            for mode in MODES:
                if mode!="call" and ref=="ready":
                    continue
                cells = []
                for route in ROUTES:
                    cells.append(" / ".join(f"{stats(p,mode,size,ref,route)[2]:,.3f}×" for p in passes))
                lines.append(f"| {size} | {ref} | {mode} | "+" | ".join(cells)+" |")
    lines += [
        "", "## Reproduction", "",
        "Run from this folder. Use a separate destination for each new pass.", "",
        "~~~sh", "python3 -IBS -bb check.py","python3 -IBS -bb audit.py verify",'work=$(mktemp -d)',
        'python3.13 -IBS -bb time_call.py --turn 1 --dest "$work/one.jsonl"',
        'python3.15 -IBS -bb time_call.py --turn 2 --dest "$work/two.jsonl"',"~~~"]
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("report","verify"))
    args = ap.parse_args()
    page = report()
    if args.action=="report":
        print(page,end="")
    else:
        assert (HERE/"RESULTS.md").read_bytes()==page.encode("utf-8")
        print("Verified 4,032 calls and 2,592 fresh launches")
