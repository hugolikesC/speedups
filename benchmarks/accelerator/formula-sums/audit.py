"""Rebuild reader rankings from the verified requests in both passes."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from measure import LABELS, NAMES, replay


def selection():
    a,b = replay(1),replay(2)
    pool = [k for k in LABELS if k not in a[2] and k not in b[2]]
    keys = sorted(pool,key=lambda k:sum(v[k] for (g,*_),v in a[4].items() if g=="applications"))
    return keys,(a,b)


def stats(values,group,best,kind=None):
    items = [row for (g,_,_,route),row in values.items() if g==group and (kind is None or route==kind)]
    assert len(items)==(18 if kind else 72)
    a,b = ([r[k] for r in items] for k in ("Original",best))
    ratios = [x/y for x,y in zip(a,b)]
    wins = sum(r>1 for r in ratios)
    ties = sum(r==1 for r in ratios)
    return mean(a)/1000,mean(b)/1000,sum(a)/sum(b),wins,ties,len(ratios)-wins-ties,min(ratios),max(ratios)


def report():
    if not __debug__:
        raise RuntimeError("enable assertions")
    ranking,passes = selection()
    best = ranking[0]
    v1,v2 = (r[0] for r in passes)
    calls = sum(r[5] for r in passes)
    f,g = (stats(r[4],"transfer",best)[2] for r in passes)
    flag = "cleared" if min(f,g)>=1.1 else "missed"
    path = f"readers/{best}/parser.py" if best!="Original" else "reader.py"
    lines = [
        "# Read a sum and choose a calculation", "",
        "[Plan](PLAN.md) · [Reference](reader.py) · [Shortcuts](readers) · [Test cases](cases) · "
        "[Reading measurements](measurements)", "",
        f"[{best}]({path}) had the lowest sum of per-input medians on the first set in pass one. "
        f"Across 72 additional inputs, the reference took {f:.3f}× and {g:.3f}× as long to read "
        f"the formulas. The selection {flag} the 1.10× requirement across both passes.", "",
        "The output of this step is a request for an exact calculation. Each measurement starts with "
        "the formula string and a dictionary. It includes parameter checks, a shortcut attempt where "
        "applicable and a full read by the reference if the shortcut declines. Arithmetic execution, "
        "imports and process launch are outside the clock. No plan or answer is reused.", "",
        "## Reading times", "",
        f"CPython {v1} ran first on an Apple Silicon Mac. The second pass used {v2} on the same machine "
        "with input and method orders reversed. Each time is the mean of per-input medians over seven "
        "shuffled blocks. Ratios above one favor the selected method. Counts and the low and high "
        "ratios refer to individual inputs.", "",
        "| Pass | Group | Calculation | Reference µs | Selected µs | Ratio | Wins / ties / losses | Low | High |",
        "| ---: | --- | --- | ---: | ---: | ---: | --- | ---: | ---: |"]
    for i,(_,_,_,_,rows,_) in enumerate(passes,1):
        for key in ("applications","transfer"):
            for item in (None,"rate","rounded","paired","grid"):
                x,y,r,w,t,l,low,high = stats(rows,key,best,item)
                lines.append(f"| {i} | {key} | {item or 'all'} | {x:.3f} | {y:.3f} | {r:.3f}× | "
                             f"{w} / {t} / {l} | {low:.3f}× | {high:.3f}× |")
    lines += [
        "", "## Selection", "",
        "The first column of times sums all 72 initial medians in pass one. The next two columns "
        "average the 72 additional medians per pass. Coverage counts how many of 144 inputs the "
        "shortcut read directly. The original reader handles all inputs itself.", "",
        "| Method | Selection sum µs | Other inputs, first µs | Other inputs, second µs | Coverage first / second |",
        "| --- | ---: | ---: | ---: | ---: |"]
    for k in ranking:
        name = "reader.py" if k=="Original" else f"readers/{k}/parser.py"
        score = sum(v[k] for (g,*_),v in passes[0][4].items() if g=="applications")/1000
        x,y = (stats(row[4],"transfer",k)[1] for row in passes)
        m,n = (row[3].get(k,144) for row in passes)
        lines.append(f"| [{k}]({name}) | {score:.3f} | {x:.3f} | {y:.3f} | {m} / {n} |")
    lines += ["","## Checks", "",
              f"Both passes together recorded {calls:,} timed reads. Every returned request matched the "
              "expected value, down to the types of its fields. The separate [examples](examples.py) "
              "check 528 application inputs and 144 known examples. At small sizes they also use a "
              "point interpreter. The [reader tests](screen.py) cover extra parentheses and spaces, "
              "rounded quantities, signs, unused parameters, changed arithmetic and incomplete inputs.", ""]
    for i,(_,counts,errors,_,_,_) in enumerate(passes,1):
        lines += [f"Pass {i} checked {counts['valid']:,} valid and {counts['invalid']:,} invalid expressions "
                  f"before timing. Methods excluded in this pass numbered {len(errors)}.", ""]
        for k,(group,j,why) in errors.items():
            lines.append(f"- [{k}](readers/{k}/parser.py) failed at example {j} ({group}, {why}).")
        if errors:
            lines.append("")
    assert best=="BJ"
    lines += ["## Second check","",
              "Before integration, [10,152 additional examples](extra.py) were tried on CPython 3.10 through "
              "3.15. Of 6,630 valid inputs, the selected reader handled 6,601 and declined 29. Every "
              "directly handled request matched the reference. All 3,522 invalid inputs were declined. "
              "The runner-up was close on the first comparison. A different input mix could change the order.", ""]
    lines += ["## Replay", "", "Run these commands from the study folder. Use separate paths for new measurements.", "",
              "~~~sh","python3 -IBS -bb examples.py","python3 -IBS -bb screen.py","python3 -IBS -bb extra.py BJ","python3 -IBS -bb audit.py verify",
              'work=$(mktemp -d)', 'python3.13 -IBS -bb measure.py --turn 1 --dest "$work/one.jsonl"',
              'python3.15 -IBS -bb measure.py --turn 2 --dest "$work/two.jsonl"',"~~~"]
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("report","verify"))
    args = ap.parse_args()
    page = report()
    if args.action == "report":
        print(page,end="")
    else:
        assert (HERE/"RESULTS.md").read_bytes() == page.encode("utf-8")
        print("Verified reader rankings and all recorded requests")
