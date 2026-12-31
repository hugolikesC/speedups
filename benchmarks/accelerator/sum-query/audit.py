"""Rebuild the installed package comparisons without launching benchmark programs."""
import argparse
from collections import Counter
import json
from math import prod
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import confirm

M=HERE/"measurements"
TITLE={"applications":"Familiar","new":"Reserved","control":"Controlled","corpus":"Documents"}


def stamp(d):
    return type(d) is str and len(d)==64 and len(bytes.fromhex(d))==32


def verify_row(rec,seq):
    assert rec["sequence"]==seq and len(rec["ns"])==len(seq)
    assert all(type(t) is int and t>0 for t in rec["ns"])
    methods=confirm.modes(rec["job"]["folder"])
    assert Counter(seq)==Counter(methods*5)
    assert all(set(seq[i:i+len(methods)])==set(methods) for i in range(0,len(seq),len(methods)))
    rec["t"]={k:median(t for t,m in zip(rec["ns"],seq) if m==k) for k in methods}


def read(turn,inputs=False):
    lines=(M/f"source-{turn}.jsonl").read_bytes().splitlines()
    assert len(lines)==149
    meta=json.loads(lines[0])
    assert meta["turn"]==turn and meta["version"]==confirm.VERSION
    assert meta["reserved"]==confirm.MANIFEST and meta["revision"]==confirm.REVISION
    assert meta["python"].startswith({1:"3.13.",2:"3.15."}[turn])
    assert meta["arch"]=="arm64" and meta["system"]=="Darwin"
    assert set(meta["modules"])=={"__init__","accelerator","sum_query","_moments","_groups"}
    assert all(stamp(d) for d in meta["modules"].values())
    specs=list(confirm.specs())
    out={}
    for n,line in zip(confirm.jobs(turn),lines[1:]):
        r=json.loads(line)
        j=r["job"]
        assert n not in out and j["id"]==n
        spec=specs[n]
        assert tuple(j[k] for k in ("folder","name","size","seed"))==spec
        assert all(stamp(j[k]) for k in ("source","formula","answer"))
        assert j["length"]>0 and j["choices"]==prod(j["rows"])
        assert 0<=j["filters"]<len(j["rows"])
        assert all(type(x) is int and 1<=x<=j["n"] for x in j["rows"])
        if j["folder"]=="control":
            assert j["n"]==int(j["size"]) and j["rows"]==[j["n"]]*4
        else:
            assert j["n"]==confirm.TARGETS[len(j["rows"])][confirm.SIZES.index(j["size"])]
        verify_row(r,confirm.sequence(n,j["folder"],turn))
        if inputs:
            assert confirm.make(n,spec)[0]==j,n
        out[n]=r
    assert sum(len(r["ns"]) for r in out.values())==2580
    return meta,[out[i] for i in range(len(specs))]


def data(inputs=False):
    assert confirm.seal(HERE/"new")==confirm.MANIFEST
    m,a=read(1,inputs)
    n,b=read(2)
    assert confirm.jobs(1)==confirm.jobs(2)[::-1]
    assert m["modules"]==n["modules"]
    for x,y in zip(a,b):
        assert x["job"]==y["job"] and x["sequence"]==y["sequence"][::-1]
    return (m,n),(a,b)


def choose(rows,folder="new",size=None):
    return [r for r in rows if r["job"]["folder"]==folder and (size is None or r["job"]["size"]==size)]


def stats(rows,k,method="A"):
    group=[r["t"] for r in rows if k in r["t"]]
    ratios=[t[k]/t[method] for t in group]
    wins=sum(x>1 for x in ratios)
    ties=ratios.count(1)
    return (sum(t[k] for t in group)/sum(t[method] for t in group),wins,ties,
            len(ratios)-wins-ties,min(ratios),max(ratios))


def passed(rows):
    return (all(stats(choose(rows,"new",size),"D")[0]>=2 for size in confirm.SIZES) and
            all(r["t"]["A"]*10<=r["t"]["D"]*11 for r in choose(rows)))


def ratio(r,k="D"):
    return r["t"][k]/r["t"]["A"]


def summary(turn,label,size,rs,methods):
    ans=[]
    for m in methods:
        rel,w,t,l,lo,hi=stats(rs,m)
        ans.append(f"| {turn} | {label} | {size} | {m} | {len(rs)} | {rel:.3f}× | {w} | {t} | {l} | "
                   f"{lo:.3f}× | {hi:.3f}× |")
    return ans


def report(inputs=False):
    meta,rounds=data(inputs)
    headline=[stats(choose(r),"D") for r in rounds]
    won="met" if all(passed(r) for r in rounds) else "missed"
    lines=["# A checked query from Python startup to exit","",
           "[Plan](README.md) · [Pass one](measurements/source-1.jsonl) · "
           "[Pass two](measurements/source-2.jsonl) · [Audit](audit.py)","",
           f'Across the 72 reserved application jobs, the direct comprehensions took '
           f'{headline[0][0]:.3f}× and {headline[1][0]:.3f}× the time of the checked '
           f'query. The checked query won {headline[0][1]} and {headline[1][1]} of '
           f'those comparisons. It {won} the full twofold target. The target applies '
           'to each size in both passes and allows no individual reserved job to take '
           'more than 10% longer than its direct counterpart.',"",
           f'The [released package](https://github.com/hugolikesC/speedups/releases/tag/v{confirm.VERSION}) '
           f'ran on one Apple Silicon Mac using the portable wheel on CPython '
           f'{meta[0]["python"]} and {meta[1]["python"]}. All 5,160 commands returned the '
           'expected output bytes and exited without errors. The second pass reversed '
           'the full sequence of jobs and each job’s command order. This changes order '
           'and Python version together. It is not a separate hardware replication.',"",
           "The timer includes launching a fresh Python process, imports, reading the JSON "
           "input, creating tuples, any parsing and checks inside the method, the calculation, "
           "writing an integer and process exit. Input generation, installation and checking "
           "the reply are outside the clock. The interpreter starts fresh but the OS can "
           "retain file pages and the installed package can have bytecode. Each timing is a "
           "single calculation. Medians use five separate processes.", "",
           "## Comparisons", "",
           "* A uses the public query interface with its normal row checks.",
           "* D executes the original generator expression with the built-in sum.",
           "* U uses the same interface as A with prevalidated rows, skipping the field checks.",
           "* X is a manual solution for the familiar application’s structure and formula.",
           "", "Each ratio divides the rival’s sum of job medians by A’s sum. Values above "
           "one favor A. The win, tie and loss counts refer to A. Totals give more weight "
           "to long jobs. Read the wins and the worst cases as well as the aggregate.", "",
           "| Pass | Set | Size | Rival | Jobs | Ratio | A wins | Ties | Losses | Min | Max |",
           "| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for turn,rows in enumerate(rounds,1):
        for folder in ("new","applications"):
            for size in (None,*confirm.SIZES):
                rs=choose(rows,folder,size)
                methods="DUX" if folder=="applications" else "DU"
                lines.extend(summary(turn,TITLE[folder],size or "all",rs,methods))
    lines.extend(["","## Where time went","",
                  "The following sums and ratios include only the 24 large reserved jobs. "
                  "A small number of direct loops can outweigh many short ones.",""])
    for turn,rows in enumerate(rounds,1):
        selection=choose(rows,"new","large")
        fastest=max(selection,key=ratio)
        worst=min(selection,key=ratio)
        long=max(selection,key=lambda r:r["t"]["D"])
        total=sum(r["t"]["D"] for r in selection)
        checked=sum(r["t"]["A"] for r in selection)
        other=stats([r for r in selection if r is not long],"D")[0]
        def item(r):
            tag=r["job"]["name"]
            return f'[{tag}](new/{tag}/README.md) at {ratio(r):.3f}×'
        lines.append(f'* Pass {turn} had D total {total/1e9:.3f} s and A total {checked/1e9:.3f} s. '
                     f'The largest ratio was {item(fastest)} and the smallest was {item(worst)}. '
                     f'Excluding the longest D job, the ratio of sums was {other:.3f}×.')
    lines.extend(["","## Four independent lists","",
        "The [controlled calculation](control.py) has a separate algebraic check. All four lists "
        "have the same length. This example holds the formula constant and changes only the list "
        "size and seed. It is deliberately excluded from every application total.","",
        "| Pass | Rows per list | Choices | A ms | D ms | U ms | D/A |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for turn,rows in enumerate(rounds,1):
        for r in choose(rows,"control"):
            j,t=r["job"],r["t"]
            lines.append(f'| {turn} | {j["n"]} | {j["choices"]:,} | '
                         + "".join(f"{t[m]/1e6:.3f} | " for m in "ADU")+f'{ratio(r):.3f}× |')
    lines.extend(["","## Installed Python sources","",
                  "The two environments reported the same source file fingerprints. The "
                  "launcher obtains these from the installed package and records the runtime "
                  "version outside the measurement loop. The offline checker verifies agreement, "
                  "not the identity or state of an external machine.", ""])
    for name,h in sorted(meta[0]["modules"].items()):
        lines.append(f"* `{name}.py` has SHA-256 `{h}`.")
    for turn,rows in enumerate(rounds,1):
        lines.extend(["",f"## Pass {turn} medians in milliseconds","",
                      "The choices column counts all possible tuples before filtering. A row filter inside an "
                      "early loop can avoid many inner iterations even in D. The job links give the "
                      "formula’s meaning. The X links describe the manual algorithm.","",
                      "| Set | Job | Size | Table lengths | Filters | Choices | A | D | U | X | D/A |",
                      "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for f in ("new","applications"):
            for rec in choose(rows,f):
                j,t=rec["job"],rec["t"]
                name=j["name"]
                shape=" × ".join(str(v) for v in j["rows"])
                expert=f'[{t["X"]/1e6:.3f}](specialists/{name}/README.md)' if "X" in t else "—"
                lines.append(f'| {TITLE[f]} | [{name}]({f}/{name}/README.md) | {j["size"]} | '
                             f'{shape} | {j["filters"]} | {j["choices"]:,} | '
                             + "".join(f"{t[m]/1e6:.3f} | " for m in "ADU")
                             + f'{expert} | {ratio(rec):.3f}× |')
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("verify","report"))
    parser.add_argument("--inputs",action="store_true")
    opts=parser.parse_args()
    text=report(opts.inputs)
    if opts.mode=="verify":
        assert (HERE/"RESULTS.md").read_bytes()==text.encode()
        print("Verified 5,160 whole commands, schedules, source manifest and report.")
    else:
        print(text,end="")
