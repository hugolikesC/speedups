"""Reconstruct all first-call and whole-process results and optionally replay the module."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from statistics import median
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import experiment as m

SHORT=("solve","control","best","first","import","after")
OUTER=m.METHODS+("best",)


def encode(value):
    return json.dumps(value,separators=(",",":"))


def route(k,n,info):
    method,work=info
    assert type(method) is int and type(work) is list and len(work)==5
    assert all(type(x) is int and 0<=x for x in work)
    assert sum(work[:4])==n and work[4]<=32
    if m.kind(k)=="bytes":
        assert method in (2,3,*range(11,19),*range(21,29))
        assert (method==2)==(n<=256)
        assert work[0 if method==2 else 3 if method==3 else 1]==n
        assert work[4]==0
    else:
        assert method==(0 if m.kind(k)=="step" else 1)


def score(order,values):
    assert type(values)==list and len(values)==len(order)==18
    samples={"outer_"+x:[] for x in m.METHODS}
    samples.update({name:[] for name in SHORT if name!="best"})
    for name,(elapsed,setup,call) in zip(order,values):
        assert type(elapsed) is int and elapsed>0
        samples["outer_"+name].append(elapsed)
        if name in m.METHODS[:3]:
            assert type(call) is int and type(setup) is int
            assert 0<call<=call+setup<=elapsed
            if name=="extension":
                assert setup>0
                samples["first"].append(setup+call)
                samples["import"].append(setup)
                samples["after"].append(call)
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
            assert list(head["binaries"])==[*m.TOOLS.values(),"extension"]
            for digest in head["binaries"].values():
                assert len(digest)==64 and bytes.fromhex(digest).hex()==digest
        raw={n:m.data(turn,n) for n in m.SIZES}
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
                expected=m.valid(tuple(value) if type(value)==list else value)
            work,values=record[4],record[6]
            route(k,n,work)
            if module:
                assert work==m.diagnostic(module,k,n,seed,raw[n],expected),(k,n,seed)
            assert line==encode([k,n,seed,expected,work,order,values])
            key=turn,k,n
            assert key not in results
            results[key]=score(order,values)
            traces[key]=(seed,expected,work,order)
        assert next(lines,None) is None
    assert len(results)==len(traces)==208
    return head,results,traces,"".join(hashes)


def groups():
    for name,keys in (("K",m.K),("K range",m.K[:6]),("K bytes",m.K[6:]),
                      ("F",m.F),("H",m.H),("J",m.J)):
        for n in (m.SIZES if name.startswith("K") else m.SIZES[:2]):
            yield name,keys,n


def compare(results,keys,n,base,target):
    def value(turn,k,name):
        return results[turn,k,n][name]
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
            f"{k} pass {t} {1/worst:.6g}×"]


def render(head,results,trace,linux=False):
    path="../" if linux else ""
    host="Debian ARM64" if linux else "macOS ARM64"
    out=[f"# FirstStep on {host}","",
         f"The [audit]({path}audit.py) reconstructs each table from the [measurements](measurements) "
         f"using the [plan]({path}PLAN.md). CPython {head['python']}, {head['cc']}, {head['rust']}, "
         f"{head['system']} {head['os']} {head['cpu']}.","","| Component | SHA-256 |","| --- | --- |"]
    out.extend(f"| {name} | `{digest}` |" for name,digest in head["binaries"].items())
    out.extend(["","Times are arithmetic means of per-job medians of three observations, in "
                "milliseconds. Best is the smaller of solve and control per file and clock. "
                "First is the median of import plus answer measured together. Import and after "
                "are separate medians of the two intervals and can sum to a different number. "
                "The direct command is StepFast for F, LoopRun for ranges and ByteStep for bytes. "
                "Checked and fast are dedicated C executables.",""])
    for label,names,prefix in (("Ready Python and first use",SHORT,""),
                               ("Process launch to exit",OUTER,"outer_")):
        out.extend(["## "+label,"","| Panel | Length | Pass | "+" | ".join(names)+" |",
                    "| --- | ---: | ---: |"+" ---: |"*len(names)])
        for name,keys,n in groups():
            for t in (1,2):
                ms=[sum(results[t,k,n][prefix+meth] for k in keys)/len(keys)/1e6 for meth in names]
                out.append(f"| {name} | {n:,} | {t} | "+" | ".join(f"{x:.6f}" for x in ms)+" |")
        out.append("")
    out.extend(["## Relative times","",
                "Divide total baseline time by total candidate time for each pass. Values above "
                "one favor the candidate. Both counts the same files winning on both passes, "
                "using strict thresholds. Worst gives the largest candidate time divided by its "
                "baseline. A worst ratio below one means every comparison improved.",""])
    for title,prefix,pairs in (
        ("In process","",(("solve","first"),("best","first"),("best","after"))),
        ("Whole process","outer_",(("solve","extension"),("best","extension"),("best","direct"),
                                    ("checked","direct"),("fast","direct"),("extension","direct"),
                                    ("fast","extension")))):
        out.extend(["### "+title,"",
                    "| Panel | Length | Baseline | Candidate | Pass 1 | Pass 2 | Wins 1 | Wins 2 | Both | Both >2× | Both >10× | Worst |",
                    "| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"])
        for name,keys,n in groups():
            for base,target in pairs:
                data=compare(results,keys,n,prefix+base,prefix+target)
                out.append(f"| {name} | {n:,} | {base} | {target} | "+" | ".join(data)+" |")
        out.append("")
    out.extend(["## Per-program checks","",
                "Each ratio is the lower of the two pass ratios. The first two columns compare "
                "ready Python against the first answer including import. After removes only import. "
                "The last three columns use whole-process totals. Route codes appear in the "
                f"[interface guide]({path}README.md).","",
                "| Program | Length | Route 1 | Route 2 | Solve / first | Best / first | Best / after | Best / extension | Best / direct | Fast C / direct |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for k in m.ALL:
        for n in (m.SIZES if k in m.K else m.SIZES[:2]):
            methods=(("solve","first"),("best","first"),("best","after"),
                     ("outer_best","outer_extension"),("outer_best","outer_direct"),("outer_fast","outer_direct"))
            ratios=[min(results[t,k,n][a]/results[t,k,n][b] for t in (1,2)) for a,b in methods]
            routes=[trace[t,k,n][2][0] for t in (1,2)]
            link=path+"../"+m.source(k).relative_to(m.ROOT).as_posix()
            out.append(f"| [{k}]({link}) | {n:,} | {routes[0]} | {routes[1]} | "+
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
        print("Verified 3,744 observations on",head["system"])
    if both:
        print("All 208 pairs agree on inputs, programs, answers, routes, work and schedules.")


if __name__=="__main__":
    main()
