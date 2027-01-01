"""Recalculate the Packet launch comparison from the recorded order and times."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import mean
from subprocess import check_output
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from launch import replay,OLD

BINARIES = {"original":OLD, "packet":"005b36b8ec18b13722abed81551b7bee3003735c03186969b4a6da23a2ae2509",
            "lean":"212090923a52607cf06fb286aeea0e48f9c09cae1caf00f2efd9a3cc9aca4c46"}
SIZES = {"grid":(3,640,100000),"paired":(8,200000,1000000),"legacy":(1,32)}
SHAPES = {"grid":("3 × 4","640 × 480","100,000 × 120,000"),
          "paired":("8","200,000","1,000,000"),"legacy":("One request","32 mixed requests")}
METHODS = {"lean":"Small Go command","python":"Python function","columns":"Column sum",
           "loop":"Python loop","original":"Packet 1.1"}
COUNTS = {"grid":2016,"paired":1728,"legacy":288}


def collect(kind):
    rows=[]
    for turn in (1,2):
        header,data,count = replay(kind,turn)
        assert count==COUNTS[kind] and header["binaries"]==BINARIES
        modes = ("old",) if kind=="legacy" else ("empty","prepared")
        for mode in modes:
            for n,shape in zip(SIZES[kind],SHAPES[kind],strict=True):
                part = [(key,val) for (m,key,size),val in data.items() if m==mode and size==n]
                assert len(part)==24 and len({k for k,_ in part})==24
                for method in METHODS:
                    if method not in part[0][1]:
                        continue
                    a = [v["packet"] for _,v in part]
                    b = [v[method] for _,v in part]
                    wins = sum(x<y for x,y in zip(a,b))
                    ties = sum(x==y for x,y in zip(a,b))
                    rows.append(dict(turn=turn,n=n,shape=shape,mode=mode,method=method,
                        packet=mean(a)/1e6,control=mean(b)/1e6,ratio=sum(b)/sum(a),
                        wins=wins,ties=ties,losses=24-wins-ties,
                        low=min(y/x for x,y in zip(a,b)),high=max(y/x for x,y in zip(a,b))))
    return rows


def all_rows():
    # Invoke each input generator in isolation. They import distinct modules
    # that have the same filenames, as in the original launch experiments.
    data={}
    for kind in SIZES:
        raw=check_output([sys.executable,"-IBS","-bb",str(Path(__file__).resolve()),"rows",kind])
        data[kind]=json.loads(raw)
    assert [len(x) for x in data.values()]==[44,36,4]
    return data


def choose(data,kind,n,method):
    rows=[r for r in data[kind] if r["n"]==n and r["method"]==method]
    order = {"empty":0, "old":0, "prepared":1}
    return sorted(rows,key=lambda r:(order[r["mode"]],r["turn"]))


def span(rows,field="ratio",unit="×",digits=2):
    numbers=[r[field] for r in rows]
    return f"{min(numbers):.{digits}f}{unit} to {max(numbers):.{digits}f}{unit}"


def headline(data):
    pairs=choose(data,"paired",1000000,"python")
    grids=choose(data,"grid",100000,"python")
    lean=[r for kind in ("grid","paired") for r in data[kind] if r["method"]=="lean"]
    old=data["legacy"]
    losses=[r for r in old if 1/r["ratio"]>1.05]
    return [
        f"With 24 different million-term schedules, the Python function took {span(pairs)} "
        f"as long as Packet from launch through exit. On 24 grids of 100,000 × 120,000 it took "
        f"{span(grids)} as long. Both versions used arithmetic shortcuts. A small Go command "
        f"that shares Packet’s arithmetic took {span(lean)} as long across the six sizes. "
        "Most of the distinction between the native program and Python may come from startup.",
        "",
        f"On existing requests, {len(losses)} of the four comparisons were more than 5% slower "
        "in Packet 1.2 than 1.1. Each comparison covers the same 24 inputs in both programs. "
        "These timings do not measure an already-running interpreter."]


def summary(data):
    lines = ["## First answer on new operations","",
        "A ratio above one favors Packet 1.2. The rule for an advantage requires at least 1.10× "
        "in both passes with both bytecode settings. Repeated runs of the native binaries share "
        "these labels for timing order only. Neither Go command uses Python bytecode.","",
        "| Operation | Size | Control | Empty first | Empty second | Prepared first | Prepared second | Meets rule |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | --- |"]
    for kind in ("grid","paired"):
        for n in SIZES[kind]:
            for method in METHODS:
                rows=choose(data,kind,n,method)
                if not rows:
                    continue
                assert len(rows)==4
                times=" | ".join(f"{r['ratio']:.3f}×" for r in rows)
                passed="Yes" if all(r["ratio"]>=1.10 for r in rows) else "No"
                lines.append(f"| {kind} | {rows[0]['shape']} | {METHODS[method]} | {times} | {passed} |")
    lines += ["","## Cost for previous commands","",
              "The change is Packet 1.2 time divided by Packet 1.1 time, minus one. "
              "A positive change means a slowdown. The flag reports increases over 5%.","",
              "| Input | Pass | Packet 1.1 ms | Packet 1.2 ms | Change | Flag | Wins / ties / losses for 1.2 |",
              "| --- | ---: | ---: | ---: | ---: | --- | ---: |"]
    for n in SIZES["legacy"]:
        for r in choose(data,"legacy",n,"original"):
            change=100*(1/r["ratio"]-1)
            flag="Yes" if change>5 else "No"
            lines.append(f"| {r['shape']} | {r['turn']} | {r['control']:.3f} | {r['packet']:.3f} | "
                         f"{change:+.2f}% | {flag} | {r['wins']} / {r['ties']} / {r['losses']} |")
    return lines


def report(data):
    lines=["# Packet 1.2 from process launch through exit","",
        "[Protocol](PLAN.md) · [Use the command](RELEASE.md) · [Reproduce the comparison](README.md) · "
        "[Runner](launch.py) · [Recorded launches](measurements) · [Typed arithmetic](../boundaries/RESULTS.md)","",
        *headline(data),"",*summary(data),"","## How to read the times","",
        "Each request was sent on standard input. The clock started before creating the process and stopped "
        "after receiving all output and collecting the exit status. The full response was checked against "
        "the expected bytes. The two Python comparisons used the original numeric JSON. Packet also had "
        "to read its command and an empty expression. The small Go program read bare JSON with its operation "
        "on the command line. The original six operations received identical JSON lines in both Packet versions.","",
        "These 8,064 fresh launches were recorded on one Apple Silicon Mac. CPython 3.13.18 was used in pass "
        "one and 3.15.3 in pass two. The second pass reversed the input order and the shuffled launch order "
        "within each job. Shortcuts were compared with ordinary Python loops and, for grids, a column sum. "
        "The twelve-billion-point loop was omitted. Installation, input generation, time waiting for work "
        "and output verification were outside the clock. Files could remain in memory. This was a test "
        "of repeated fresh processes, with no background server or saved answers.","",
        "Each timing cell below is the arithmetic mean of 24 per-input medians in milliseconds. Each median "
        "uses three launches. Ratios use summed medians. Individual wins, ties and losses compare those medians "
        "for each input. The final column gives the lowest and highest individual ratios. Short runs can vary "
        "with system load, so retain the slower results when choosing a command."]
    for kind in ("grid","paired"):
        lines += ["", "## "+("Grid" if kind=="grid" else "Paired schedule")+" details", "",
            "| Size | Bytecode | Pass | Control | Control ms | Packet ms | Ratio | Wins / ties / losses | Individual range |",
            "| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |"]
        for n in SIZES[kind]:
            for method in METHODS:
                for r in choose(data,kind,n,method):
                    lines.append(f"| {r['shape']} | {r['mode']} | {r['turn']} | {METHODS[method]} | "
                         f"{r['control']:.3f} | {r['packet']:.3f} | {r['ratio']:.3f}× | "
                         f"{r['wins']} / {r['ties']} / {r['losses']} | {r['low']:.3f}× to {r['high']:.3f}× |")
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("rows","report","verify"))
    p.add_argument("kind",choices=SIZES,nargs="?")
    a=p.parse_args()
    if a.action=="rows":
        print(json.dumps(collect(a.kind)))
    elif a.action=="report":
        print(report(all_rows()),end="")
    else:
        assert (HERE/"RESULTS.md").read_bytes()==report(all_rows()).encode("utf-8")
        print("Verified 8,064 Packet launches")
