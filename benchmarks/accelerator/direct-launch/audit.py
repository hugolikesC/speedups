"""Verify the recorded paired trials and reconstruct every published ratio."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import study as s

VERSIONS=("py310","py313","py315")
CLOCKS=("First answer","First call","Whole process","Import")
CASES=tuple(s.panel(1))
SETS={"All":CASES,"Utilities":CASES[:16],"Python jobs":CASES[16:20],"FirstStep":CASES[20:]}


def hash_ok(h):
    return type(h)==str and len(h)==64 and bytes.fromhex(h).hex()==h


def score(order,times):
    assert type(times)==list and len(times)==len(order)==10
    records={name:[[] for _ in CLOCKS] for name in s.METHODS}
    for name,entry in zip(order,times):
        assert type(entry)==list and len(entry)==3 and all(type(x)==int and x>0 for x in entry)
        wall,setup,call=entry
        assert call+setup<=wall
        for dst,value in zip(records[name],(setup+call,call,wall,setup)):
            dst.append(value)
    assert all(len(row)==5 for group in records.values() for row in group)
    return {(name,clock):median(row) for name,group in records.items() for clock,row in zip(CLOCKS,group)}


def read(folder=None,versions=VERSIONS,extra=()):
    sources=s.pins()+[s.digest(p.read_bytes()) for p in extra]
    folder=folder or HERE/"measurements"
    names={f"{v}-{t}.jsonl" for v in versions for t in (1,2)}
    assert {p.name for p in folder.glob("*.jsonl")}==names
    results={}
    references={}
    hashes=[]
    heads={}
    for ver in versions:
        for turn in (1,2):
            path=folder/f"{ver}-{turn}.jsonl"
            raw=path.read_bytes()
            assert raw.endswith(b"\n") and b"\r" not in raw
            hashes.append(f"{s.digest(raw)}  measurements/{path.name}\n")
            lines=iter(raw.decode("ascii").splitlines())
            first=next(lines)
            row=json.loads(first)
            facts={k:row[k] for k in ("python","os","cpu","extension","size","tools")}
            assert facts==heads.setdefault(ver,facts)
            assert "py"+"".join(row["python"].split(".")[:2])==ver
            assert row["cpu"]=="arm64" and hash_ok(row["extension"])
            assert type(row["size"])==int and row["size"]>0
            tools=row["tools"]
            assert tuple(tools)==CASES and all(hash_ok(d) for d in tools.values())
            assert len({tools[k] for k in SETS["Python jobs"]})==1
            assert {tools[k] for k in SETS["FirstStep"]}=={s.expected_engine(turn)}
            data=[s.digest(x) for x in s.inputs(turn).values()]
            required=dict(turn=turn,python=facts["python"],os=facts["os"],cpu=facts["cpu"],
                          extension=facts["extension"],size=facts["size"],sources=sources,
                          inputs=data,tools=tools)
            assert first==s.encode(required)
            for name,order in s.schedule(turn):
                line=next(lines)
                row=json.loads(line)
                code={"nonzero":1,"compare":1,"py-error":3}.get(name,0)
                streams,times=row[2],row[4]
                assert type(streams)==list and len(streams)==2
                for length,digest in streams:
                    assert type(length)==int and 0<=length<=8*1024**2 and hash_ok(digest)
                    assert (length==0)==(digest==s.digest(b""))
                assert streams==references.setdefault((turn,name),streams)
                assert line==s.encode([name,code,streams,order,times])
                assert (ver,turn,name) not in results
                results[ver,turn,name]=score(order,times)
            assert next(lines,None) is None
    assert len(results)==48*len(versions) and len(references)==48
    assert len({v["os"] for v in heads.values()})==1
    for name in SETS["Utilities"]:
        assert len({v["tools"][name] for v in heads.values()})==1
    return heads,results,"".join(hashes)


def summary(results,ver,keys,clock):
    def time(turn,k,method):
        return results[ver,turn,k][method,clock]
    def total(turn,method):
        return sum(time(turn,k,method) for k in keys)
    def ratio(turn,k):
        return time(turn,k,"standard")/time(turn,k,"native")
    means=[total(t,m)/len(keys)/10**6 for t in (1,2) for m in s.METHODS]
    both=[min(ratio(1,k),ratio(2,k)) for k in keys]
    ratios=[total(t,"standard")/total(t,"native") for t in (1,2)]
    wins=[sum(r>threshold for r in both) for threshold in (1,2,10)]
    worst=min((ratio(t,k),k,t) for t in (1,2) for k in keys)
    return means,ratios,wins,worst


def decision(results,ver,clock):
    _,ratios,wins,_=summary(results,ver,CASES,clock)
    floor=min(min(summary(results,ver,keys,clock)[1]) for name,keys in SETS.items() if name!="All")
    ok=min(ratios)>1.25 and wins[0]>=18 and floor>1.05
    return [f"{v:.6g}" for v in ratios]+list(map(str,wins))+[f"{floor:.6g}","pass" if ok else "miss"]


def render(heads,results):
    out=["# Direct launch on macOS ARM64","",
         f"One Mac running macOS {heads['py310']['os']}. Each of the 24 commands has two turns with five "
         "observations per path and turn. Each observation uses a fresh parent interpreter. "
         "[Plan](PLAN.md) · [Results](RESULTS.md) · [Records](measurements) · [Audit](audit.py)","",
         "| Python | Module bytes | SHA-256 |","| --- | ---: | --- |"]
    for h in heads.values():
        out.append(f"| {h['python']} | {h['size']:,} | `{h['extension']}` |")
    out.extend(["","## Test decisions","",
        "All ratios divide the standard total by the direct total. Above one favors direct launch. "
        "The first answer includes import and the call together. The call clock starts just after import. "
        "Whole process includes launching and collecting the parent itself. Both counts the same commands "
        "clearing the threshold in both turns. Floor is the smallest family ratio over both turns.","",
        "| Python | Clock | Turn 1 | Turn 2 | Both | Both >2× | Both >10× | Floor | Decision |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |"])
    for ver in VERSIONS:
        for clock in CLOCKS[:3]:
            out.append("| "+" | ".join([heads[ver]["python"],clock]+decision(results,ver,clock))+" |")
    for clock in CLOCKS:
        out.extend(["","## "+clock,"",
            "Times are means of per-job medians in milliseconds. The last column gives the smallest ratio, job and turn.",
            "","| Python | Group | Standard 1 | Direct 1 | Standard 2 | Direct 2 | Ratio 1 | Ratio 2 | Both | Both >2× | Both >10× | Worst |",
            "| --- | --- |"+" ---: |"*9+" --- |"])
        for ver in VERSIONS:
            for group,keys in SETS.items():
                means,ratios,wins,(loss,k,t)=summary(results,ver,keys,clock)
                row=[heads[ver]["python"],group]+[f"{x:.6g}" for x in means+ratios]
                row+=list(map(str,wins))+[f"{loss:.5g} {k} turn {t}"]
                out.append("| "+" | ".join(row)+" |")
    out.extend(["","## Individual commands","",
        "Entries are the smaller of the two per-command ratios. The [panel](study.py) gives the exact arguments.","",
        "| Python | Command | First answer | Call | Whole process | Import |",
        "| --- | --- | ---: | ---: | ---: | ---: |"])
    for ver in VERSIONS:
        for k in CASES:
            row=[heads[ver]["python"],k]+[f"{min(summary(results,ver,[k],c)[1]):.6g}" for c in CLOCKS]
            out.append("| "+" | ".join(row)+" |")
    return "\n".join(out)+"\n"


def ready_comparison(heads):
    folder=HERE/"ready"
    files=[folder/k for k in ("request.py","repeat.py","PLAN.md")]
    ver="py315"
    rerun,results,hashes=read(folder/"measurements",(ver,),files)
    assert heads[ver]==rerun[ver]
    for turn in (1,2):
        name=f"measurements/py315-{turn}.jsonl"
        one,two=[(p/name).read_bytes().splitlines()[1:] for p in (HERE,folder)]
        for x,y in zip(one,two):
            assert json.loads(x)[:4]==json.loads(y)[:4]
    rows=["# Standard launcher already imported","",
        "CPython "+heads[ver]["python"]+". The [follow-up plan](PLAN.md) changes the parent state for both launchers. "
        "First answer still charges the direct import. The standard import finds an existing module. "
        "Whole process includes the early import on both sides. The [audit](../audit.py) also checks the original "
        "output digests, programs and schedules. [Results](../RESULTS.md) · [Recorded observations](measurements)","",
        "| Clock | Turn 1 | Turn 2 | Both | Both >2× | Both >10× | Floor | Decision |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for clock in CLOCKS[:3]:
        rows.append("| "+" | ".join([clock]+decision(results,ver,clock))+" |")
    rows.extend(["","Times are milliseconds per job. Ratios divide standard by direct. Both counts strict wins "
        "on the same jobs in both turns. Floor is the lowest family total ratio across both turns.","",
        "| Clock | Group | Standard 1 | Direct 1 | Standard 2 | Direct 2 | Ratio 1 | Ratio 2 | Both | Worst |",
        "| --- | --- |"+" ---: |"*7+" --- |"])
    for clock in CLOCKS[:3]:
        for group,keys in SETS.items():
            means,ratios,wins,(worst,k,t)=summary(results,ver,keys,clock)
            row=[clock,group]+[f"{x:.6g}" for x in means+ratios]+[str(wins[0]),f"{worst:.6g} {k} turn {t}"]
            rows.append("| "+" | ".join(row)+" |")
    rows.extend(["","## Lower ratio over the two turns","",
        "| Job | First answer | First call | Whole process |","| --- | ---: | ---: | ---: |"])
    for k in CASES:
        row=[k]+[f"{min(summary(results,ver,[k],clock)[1]):.6g}" for clock in CLOCKS[:3]]
        rows.append("| "+" | ".join(row)+" |")
    return "\n".join(rows)+"\n",hashes


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("write","verify"))
    args=cli.parse_args()
    heads,results,hashes=read()
    additional,more=ready_comparison(heads)
    for name,content in (("TABLES.md",render(heads,results)),("measurements.sha256",hashes),
                         ("ready/TABLES.md",additional),("ready/measurements.sha256",more)):
        path=HERE/name
        if args.mode=="write":
            path.write_bytes(content.encode("utf-8"))
        else:
            assert path.read_bytes()==content.encode("utf-8")
    print("Verified 1,440 original and 480 follow-up observations with matching streams")
