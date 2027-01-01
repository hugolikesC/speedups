"""Check the first-application and first-call tables from all archived observations."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import trial as m

PANELS = (
    ("F",m.NEW,1_000_000),("F",m.NEW,8),("F",m.NEW,10_000_000),
    ("E",m.base.NEW,10_000_000),
    ("A–E",m.DEV,1_000_000),("A–E",m.DEV,8),
    ("A–F",m.ALL,1_000_000),("A–F",m.ALL,8),
)


def line(x):
    return json.dumps(x,separators=(",",":"))


def checked(folder,replay,library=None):
    hashes = m.sources()
    receipts = []
    jobs,work,machine = {},{},None
    assert {f.name for f in folder.glob("*.jsonl")} == {
        f"{group}-{turn}.jsonl" for group in m.GROUPS for turn in (1,2)}
    engine = m.StepFast(library) if library else None
    for group,(names,_) in m.GROUPS.items():
        for turn in (1,2):
            file = folder/f"{group}-{turn}.jsonl"
            raw = file.read_bytes()
            receipts.append(f"{sha256(raw).hexdigest()}  measurements/{file.name}\n")
            stream = iter(raw.decode("ascii").splitlines())
            text = next(stream)
            meta = json.loads(text)
            assert list(meta)==["group","turn","python","cc","rust","system","os","cpu","binaries","sources"]
            if machine is None:
                machine = {k:meta[k] for k in list(meta)[2:-1]}
                assert list(machine["binaries"])==["steprun","stepfast","library"]
                assert all(len(bytes.fromhex(h))==32 for h in machine["binaries"].values())
            assert text==line(dict(group=group,turn=turn,**machine,sources=hashes))
            for k in (names if turn==1 else names[::-1]):
                code = m.translate(m.program(k).read_text(encoding="ascii"))
                assert next(stream)==line([k,sha256(code.encode("ascii")).hexdigest()])
            for k,n,order in m.plan(group,turn):
                text = next(stream)
                row = json.loads(text)
                arg = m.seed(turn,k)
                if replay:
                    start,answer = m.reference(k,arg,n)
                else:
                    start,answer = tuple(row[3]),tuple(row[4])
                    m.base.previous.checked(start)
                    m.base.previous.checked(answer)
                report,times = row[5],row[-1]
                assert list(report)==["concrete","polynomial","cycle","native","proofs"]
                assert all(type(t) is int and t>=0 for t in report.values())
                assert sum(list(report.values())[:4])==n and report["proofs"]<=32
                if engine:
                    current = engine.report(m.program(k).read_bytes(),arg,n)
                    assert current.pop("state")==answer and report==current
                assert text==line([k,arg,n,start,answer,report,order,times])
                assert len(times)==len(order)==24
                for method,(outer,inner) in zip(order,times):
                    assert type(outer) is int and outer>0
                    if method in m.PYTHON:
                        assert type(inner) is int and 0<inner<=outer
                    else:
                        assert inner is None
                values = {method:median(t[0] for label,t in zip(order,times) if method==label)
                          for method in m.METHODS}
                for method in m.PYTHON:
                    values["in_"+method] = median(t[1] for label,t in zip(order,times) if method==label)
                assert all(type(x) is int and x>0 for x in values.values())
                for prefix in ("","in_"):
                    values[prefix+"best"]=min(values[prefix+"ordinary"],values[prefix+"specialist"])
                assert (turn,n,k) not in jobs
                jobs[turn,n,k] = values
                work[turn,n,k] = report
            assert next(stream,None) is None
    assert len(jobs)==len(work)==252
    return jobs,work,machine,"".join(receipts)


PAIRS = (
    ("Base / combined","steprun","stepfast"),
    ("Best Python / combined","best","stepfast"),
    ("Checked C / combined","checked","stepfast"),
    ("Unchecked C / combined","compiled","stepfast"),
    ("Best ready Python / fresh","in_best","in_fresh"),
    ("Best ready Python / loaded","in_best","in_loaded"),
    ("Ordinary / loaded","in_ordinary","in_loaded"),
)


def skipped(record):
    return record["cycle"]+record["polynomial"]


def render(jobs,work,machine):
    out = ["# StepFast measurements", "",
           "Generated from [the four complete records](measurements) with [audit.py](audit.py). "
           "Each table cell uses medians of three launches per method, program and input. "
           "Times are the arithmetic means of those medians, in milliseconds. "
           "Ratios use sums of the corresponding medians. The better Python control is the "
           "lower time of the literal loop and the independently supplied solution on that job. "
           "It can differ for the two clocks. See the [plan](PLAN.md).", "",
           f"CPython {machine['python']}, {machine['cc']}, {machine['rust']}, "
           f"{machine['system']} {machine['os']} {machine['cpu']}.", ""]
    for k,h in machine["binaries"].items():
        out.append(f"- {k} `{h}`")
    for title,cols,headers in [
        ("Complete command, from process launch",
         ["ordinary","specialist","best","stepfast","steprun","checked","compiled","fresh","loaded"],
         ["Ordinary","Specialist","Better","StepFast","StepRun","Checked C","Fast C","Fresh host","Loaded host"]),
        ("First calculation inside Python",
         ["in_ordinary","in_specialist","in_best","in_fresh","in_loaded"],
         ["Ordinary","Specialist","Better","Fresh","Loaded"])]:
        out += ["", "## "+title, "",
                "| Set | Ticks | Pass | "+" | ".join(headers)+" |",
                "| --- | ---: | ---: |"+" ---: |"*len(cols)]
        for label,names,n in PANELS:
            for turn in (1,2):
                times = [sum(jobs[turn,n,k][col] for k in names)/len(names)/1e6 for col in cols]
                row = " | ".join(f"{t:.6f}" for t in times)
                out.append(f"| {label} | {n:,} | {turn} | {row} |")
    out += ["", "Fresh includes loading the Python wrapper and shared library. Loaded starts "
            "with both ready. Neither has seen the rule. The two host columns above time the "
            "entire processes that report those numbers, including interpreter startup.", "",
            "## Ratios and individual wins", "",
            "Base is StepRun and combined is StepFast. Ratios above one favor the method on the right. "
            "Counts in the last three numeric columns require the same file to clear the specified "
            "threshold on both passes. The worst column is the largest time on the right divided by "
            "the time on the left. A worst case below one means all files won twice.", "",
            "| Set | Ticks | Ratio | Pass 1 | Pass 2 | Wins 1 | Wins 2 | Both | Both >1.10× | Both >10× | Worst case |",
            "| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for label,names,n in PANELS:
        for name,left,right in PAIRS:
            def total(t,key):
                return sum(jobs[t,n,k][key] for k in names)
            scores = {(t,k):jobs[t,n,k][left]/jobs[t,n,k][right]
                      for t in (1,2) for k in names}
            aggregates = " | ".join(f"{total(t,left)/total(t,right):.5f}" for t in (1,2))
            per = " | ".join(str(sum(scores[t,k]>1 for k in names)) for t in (1,2))
            minima = [min(scores[t,k] for t in (1,2)) for k in names]
            counts = " | ".join(str(sum(x>c for x in minima)) for c in (1,1.1,10))
            loss,t,k = max((1/x,t,k) for (t,k),x in scores.items())
            out.append(f"| {label} | {n:,} | {name} | {aggregates} | {per} | {counts} | {k} pass {t} {loss:.5g}× |")
    out += ["", "## Step accounting", "",
            "Work counts use an untimed call to the same library. Each tick belongs to exactly one "
            "of the first four counts. Proof attempts are extra work, separate from the tick total.", "",
            "| Set | Ticks | Pass | Concrete | Polynomial | Cycle | Native | Proofs | Files over 99% skipped |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for label,names,n in PANELS:
        for t in (1,2):
            rows = [work[t,n,k] for k in names]
            counts = " | ".join(f"{sum(row[key] for row in rows):,}" for key in rows[0])
            over = sum(skipped(row)*100>99*n for row in rows)
            out.append(f"| {label} | {n:,} | {t} | {counts} | {over}/{len(names)} |")
    out += ["", "## Every program", "",
            "The first two numbers count skipped ticks. Each remaining cell is the smaller "
            "of the two ratios for the file, without pooling programs. Columns for the command "
            "and first Python call use separate clocks.", "",
            "| File | Ticks | Skips 1 | Skips 2 | Base / combined | Best Python / combined | Fast C / combined | Best ready / fresh | Best ready / loaded |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for k in m.NEW+m.DEV:
        path = ("unseen" if k in m.NEW else "../applications" if k.startswith("e") else
                "../../transfer" if k.startswith("d") else "../../../programs")
        for n in (8,1_000_000,10_000_000):
            if (1,n,k) not in jobs:
                continue
            cells = [f"{skipped(work[t,n,k]):,}" for t in (1,2)]
            for i in (0,1,3,4,5):
                _,a,b = PAIRS[i]
                cells.append(f"{min(jobs[t,n,k][a]/jobs[t,n,k][b] for t in (1,2)):.5g}")
            out.append(f"| [{k}]({path}/{k}.py) | {n:,} | "+" | ".join(cells)+" |")
    return "\n".join(out)+"\n"


def main():
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("write","verify","tables"))
    parser.add_argument("--library",type=Path)
    args = parser.parse_args()
    jobs,work,meta,pins = checked(HERE/"measurements",args.action!="tables",args.library)
    for f,value in (("TABLES.md",render(jobs,work,meta)), ("measurements.sha256",pins)):
        path = HERE/f
        if args.action=="write":
            path.write_bytes(value.encode("utf-8"))
        elif path.read_bytes()!=value.encode("utf-8"):
            raise ValueError("mismatch in "+f)
    print("Checked 6,048 timed launches and 3,024 first calls across 252 jobs.")


if __name__=="__main__":
    main()
