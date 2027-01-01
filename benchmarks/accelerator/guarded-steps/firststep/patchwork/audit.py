"""Reconstruct all first-call and whole-process results and optionally replay the module."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from statistics import median
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import trial as m

SHORT=("solve","control","best","released","old","new","released_import","old_import","new_import","released_call","old_call","new_call")
OUTER=("solve","control","best","released","old","new","tool","direct","combined","checked","fast")


def encode(value):
    return json.dumps(value,separators=(",",":"))


def score(order,values):
    assert type(values)==list and len(values)==len(order)==30
    samples={"outer_"+x:[] for x in m.METHODS}
    samples.update({name:[] for name in SHORT if name!="best"})
    for name,(elapsed,setup,call) in zip(order,values):
        assert type(elapsed) is int and elapsed>0
        samples["outer_"+name].append(elapsed)
        if name in m.METHODS[:5]:
            assert type(call) is int and type(setup) is int
            assert 0<call<=call+setup<=elapsed
            if name in ("released","old","new"):
                assert setup>0
                samples[name].append(setup+call)
                samples[name+"_import"].append(setup)
                samples[name+"_call"].append(call)
            else:
                assert setup==0
                samples[name].append(call)
        else:
            assert setup is call is None
    assert all(len(seq)==3 for seq in samples.values())
    results={key:median(seq) for key,seq in samples.items()}
    for prefix in ("","outer_"):
        results[prefix+"best"]=min(results[prefix+"solve"],results[prefix+"control"])
    return results


def read(root,replay,module):
    files=root/"measurements"
    assert {p.name for p in files.glob("*.jsonl")}=={"pass-1.jsonl","pass-2.jsonl"}
    pins=m.verify_sources()
    head=None
    results={}
    traces={}
    hashes=[]
    for turn in (1,2):
        path=files/f"pass-{turn}.jsonl"
        text=path.read_bytes()
        assert text.endswith(b"\n") and b"\r" not in text
        hashes.append(sha256(text).hexdigest()+"  measurements/"+path.name+"\n")
        lines=iter(text.decode("ascii").splitlines())
        first=next(lines)
        if head is None:
            record=json.loads(first)
            head={k:record[k] for k in ("python","cc","rust","system","os","cpu","binaries")}
            valid=("Darwin","arm64") if root==HERE else ("Linux","aarch64")
            assert (head["system"],head["cpu"])==valid
            assert list(head["binaries"])==["release","tool","previous","command","new","combined"]
            for digest in head["binaries"].values():
                assert len(digest)==64 and bytes.fromhex(digest).hex()==digest
        original=m.old_hashes(head["system"],turn)
        assert all(head["binaries"][key]==digest for key,digest in original.items())
        raw=m.inputs(turn)
        data=[sha256(buf).hexdigest() for buf in raw.values()]
        assert first==encode(dict(turn=turn,**head,sources=pins,data=data))
        for k in (m.ALL if turn==1 else m.ALL[::-1]):
            assert next(lines)==encode([k,sha256(m.c_source(k)).hexdigest()])
        for k,n,seed,order in m.plan(turn):
            line=next(lines)
            record=json.loads(line)
            if replay:
                expected=m.reference(k,n,seed,raw[n])
            else:
                value=record[3]
                expected=m.m.valid(tuple(value) if type(value)==list else value)
            work,values=record[4],record[6]
            m.ensure("bytes",work[0],work[1],m.SIZES[n])
            if n=="uniform":
                assert work[0] not in (62,63)
            if module:
                assert work==m.diagnostic(module,k,n,seed,raw[n],expected),(k,n,seed)
            assert line==encode([k,n,seed,expected,work,order,values])
            key=turn,k,n
            assert key not in results
            results[key]=score(order,values)
            traces[key]=(seed,expected,work,order)
        assert next(lines,None) is None
    assert len(results)==len(traces)==264
    return head,results,traces,"".join(hashes)


def groups():
    yield "All eight",tuple((k,n) for k in m.N for n in m.HELD)
    for n in m.SIZES:
        yield n,tuple((k,n) for k in m.N)
    for k in m.N:
        yield k,tuple((k,n) for n in m.HELD)


def compare(results,keys,base,target):
    def value(turn,k,name):
        return results[turn,k[0],k[1]][name]
    def total(t,field):
        return sum(value(t,k,field) for k in keys)
    def ratio(t,k):
        return value(t,k,base)/value(t,k,target)
    totals=[total(t,base)/total(t,target) for t in (1,2)]
    wins=[sum(ratio(t,k)>1 for k in keys) for t in (1,2)]
    both=[min(ratio(t,k) for t in (1,2)) for k in keys]
    worst,t,k=min((ratio(t,k),t,k) for t in (1,2) for k in keys)
    return [*(f"{x:.6g}" for x in totals),*map(str,wins),
            *(str(sum(x>threshold for x in both)) for threshold in (1,2,10)),
            f"{k[0]} {k[1]} pass {t} {1/worst:.6g}×"]


def decisions(results,trace):
    _,pool=next(groups())
    out=["","## The eight held-out input types","",
         "Each input type crosses all twelve N programs. Both counts the same pairs winning in "
         "both passes. The first two rows require totals above 1.25 and at least 60 repeat wins, "
         "six inputs with eight wins and eight programs with five. The last two require both totals "
         "above ten and 64 repeated tenfold gains across six inputs and eight programs. Only the final "
         "diagnostic excludes import.","",
         "| First answer baseline | Pass 1 | Pass 2 | Both | Inputs | Programs | Decision |",
         "| --- | ---: | ---: | ---: | ---: | ---: | --- |"]
    for title,a,b,each in (("0.2.0","released","new",1),
                          ("One region","old","new",1),
                          ("Ready Python 10×","best","new",10),
                          ("One region call alone 10×","old_call","new_call",10)):
        def total(t,field):
            return sum(results[t,k,n][field] for k,n in pool)
        wins=[(k,n) for k,n in pool if all(results[t,k,n][a]>each*results[t,k,n][b] for t in (1,2))]
        datasets=sum(sum(n==x for k,n in wins)>=(8 if each==1 else 1) for x in m.HELD)
        functions=sum(sum(k==y for k,n in wins)>=(5 if each==1 else 1) for y in m.N)
        ok=(datasets>=6 and functions>=8 and len(wins)>=(60 if each==1 else 64)
            and all(total(t,a)>(1.25 if each==1 else 10)*total(t,b) for t in (1,2)))
        cells=compare(results,pool,a,b)[:2]+list(map(str,[len(wins),datasets,functions]))
        out.append(f"| {title} | "+" | ".join(cells)+(" | pass |" if ok else " | miss |"))
    out.extend(["","## Skipped updates","",
                "The first row pair covers the 96 main jobs. Each input row below it covers twelve. "
                "Only routes 62 and 63 count. The two uniform checks flag a total ratio below 0.95 "
                "against either previous module.","",
                "| Input | Pass | One region | Several | Input bytes | Updates skipped | Uniform check |",
                "| --- | ---: | ---: | ---: | ---: | ---: | --- |"])
    for label,keys in groups():
        if label in m.N:
            continue
        for t in (1,2):
            work=[trace[t,k,n][2] for k,n in keys]
            count=[sum(route==tag for route,c in work) for tag in (62,63)]
            skipped=sum(c[2] for route,c in work if route in (62,63))
            check="n/a"
            if label=="uniform":
                def cost(field):
                    return sum(results[t,k,n][field] for k,n in keys)
                check="flag" if 100*min(cost("released"),cost("old"))<95*cost("new") else "clear"
            out.append(f"| {label} | {t} | {count[0]} | {count[1]} | "
                       f"{len(keys)*1000000:,} | {skipped:,} | {check} |")
    return out


def render(head,results,trace,linux=False):
    path="../" if linux else ""
    host="Debian ARM64" if linux else "macOS ARM64"
    out=[f"# Multiple regions on {host}","",
         f"The [audit]({path}audit.py) reconstructs each result from [two passes](measurements) "
         f"using the [plan]({path}PLAN.md). CPython {head['python']}, {head['cc']}, {head['rust']}, "
         f"{head['system']} {head['os']} {head['cpu']}.","","| Component | SHA-256 |","| --- | --- |"]
    out.extend(f"| {name} | `{digest}` |" for name,digest in head["binaries"].items())
    out.extend(decisions(results,trace))
    out.extend(["","## Cost per job","",
        "Each time is an arithmetic mean of per-program medians of three observations, in milliseconds. "
        "Best selects the quicker of solve and control separately per job and clock. "
        "Released, old and new are 0.2.0, the one-region build and this candidate. The in-process clock includes import and the "
        "first call paired within each observation. Import and call columns are medians of "
        "separate intervals. Tool is the released command, direct the one-region executable and combined the "
        "single new executable. Checked and fast are dedicated prebuilt C controls.",""])
    for label,names,prefix in (("First answer",SHORT,""),("Process launch to exit",OUTER,"outer_")):
        out.extend(["### "+label,"","| Group | Pass | "+" | ".join(names)+" |",
                    "| --- | ---: |"+" ---: |"*len(names)])
        for name,keys in groups():
            for t in (1,2):
                ms=[sum(results[t,k,n][prefix+field] for k,n in keys)/len(keys)/1e6 for field in names]
                out.append(f"| {name} | {t} | "+" | ".join(f"{x:.6f}" for x in ms)+" |")
        out.append("")
    out.extend(["## Relative times","",
                "Divide total baseline time by total candidate time for each pass. Values above "
                "one favor the candidate. Both counts the same files winning on both passes, "
                "using strict thresholds. Worst gives the largest candidate time divided by its "
                "baseline. A worst ratio below one means every comparison improved.",""])
    groups_of_pairs=(
        ("In process","",(("released","new"),("old","new"),("solve","new"),("control","new"),("best","new"),
                          ("released_call","new_call"),("released_import","new_import"),
                          ("best","new_call"),("old_call","new_call"),("old_import","new_import"))),
        ("Whole process","outer_",(("tool","combined"),("direct","combined"),("best","combined"),("solve","combined"),
                                    ("control","combined"),("checked","combined"),("fast","combined"),
                                    ("released","new"),("old","new"),("best","new"),("fast","new"))))
    for title,prefix,pairs in groups_of_pairs:
        out.extend(["### "+title,"",
                    "| Group | Baseline | Candidate | Pass 1 | Pass 2 | Wins 1 | Wins 2 | Both | Both >2× | Both >10× | Worst |",
                    "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"])
        for name,keys in groups():
            for base,target in pairs:
                data=compare(results,keys,prefix+base,prefix+target)
                out.append(f"| {name} | {base} | {target} | "+" | ".join(data)+" |")
        out.append("")
    out.extend(["## Per-program checks","",
                "Each ratio is the lower of two pass ratios. The first four ratios include import. "
                "The fifth compares first calls after import. The last four use whole processes. "
                f"Route codes are explained in the [interface guide]({path}README.md).","",
                "| Program | Input | Route 1 | Route 2 | Released / new | Old / new | Solve / new | Best / new | Old call / new call | Tool / combined | Direct / combined | Best / combined | Fast C / combined |",
                "| --- |"+" ---: |"*12])
    for k in m.N:
        for n in m.SIZES:
            methods=(("released","new"),("old","new"),("solve","new"),("best","new"),("old_call","new_call"),
                     ("outer_tool","outer_combined"),("outer_direct","outer_combined"),("outer_best","outer_combined"),("outer_fast","outer_combined"))
            ratios=[min(results[t,k,n][a]/results[t,k,n][b] for t in (1,2)) for a,b in methods]
            routes=[trace[t,k,n][2][0] for t in (1,2)]
            link=path+"../../"+m.source(k).relative_to(m.m.ROOT).as_posix()
            out.append(f"| [{k}]({link}) | {n} | {routes[0]} | {routes[1]} | "+
                       " | ".join(f"{x:.6g}" for x in ratios)+" |")
    return "\n".join(out)+"\n"


def main():
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("write","verify","tables"))
    cli.add_argument("--extension",type=Path)
    cli.add_argument("--linux",action="store_true",help="require both systems")
    a=cli.parse_args()
    module=None
    if a.extension:
        folder=a.extension.resolve()
        sys.path.insert(0,str(folder))
        import firststep as module
        assert Path(module.__file__).resolve().parent==folder
    both=a.linux or (HERE/"linux/measurements.sha256").exists()
    first=None
    for base in ((HERE,HERE/"linux") if both else (HERE,)):
        head,results,traces,hashes=read(base,first is None and a.mode!="tables",
                                        module if first is None else None)
        if first is None:
            first=traces
        else:
            assert first==traces
        for name,report in (("TABLES.md",render(head,results,traces,base!=HERE)),
                            ("measurements.sha256",hashes)):
            path=base/name
            value=report.encode("utf-8")
            if a.mode=="write":
                path.write_bytes(value)
            elif path.read_bytes()!=value:
                raise ValueError(path)
        print("Verified 7,920 observations on",head["system"])
    if both:
        print("All 264 pairs agree on inputs, programs, answers, routes, work and schedules.")


if __name__=="__main__":
    main()
