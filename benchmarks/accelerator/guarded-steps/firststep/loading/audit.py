"""Reconstruct all paired timing totals. Optionally repeat the separate routing check."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import paired as p

CLOCKS=("first","import","call","process")


def score(order,observations):
    assert type(observations)==list and len(observations)==len(order)==6
    rows={name:{key:[] for key in CLOCKS} for name in p.NAMES}
    for name,entry in zip(order,observations):
        assert type(entry)==list and len(entry)==3 and all(type(x)==int and x>0 for x in entry)
        elapsed,setup,call=entry
        assert setup+call<=elapsed
        for key,value in zip(CLOCKS,(setup+call,setup,call,elapsed)):
            rows[name][key].append(value)
    assert all(len(s)==3 for row in rows.values() for s in row.values())
    return {(name,k):median(vals) for name,row in rows.items() for k,vals in row.items()}


def read(modules=None):
    pins=p.pins()
    head=None
    hashes=[]
    table={}
    fallback={}
    folder=HERE/"measurements"
    assert sorted(f.name for f in folder.glob("*.jsonl"))==["pass-1.jsonl","pass-2.jsonl"]
    for turn in (1,2):
        logs,checked,data,plan=p.jobs(turn)
        path=folder/f"pass-{turn}.jsonl"
        raw=path.read_bytes()
        assert raw.endswith(b"\n") and b"\r" not in raw
        hashes.append(f"{sha256(raw).hexdigest()}  measurements/{path.name}\n")
        lines=iter(raw.decode("ascii").splitlines())
        first=next(lines)
        if head is None:
            values=json.loads(first)
            head={key:values[key] for key in ("python","os","system","cpu","files")}
            assert (head["system"],head["cpu"])==("Darwin","arm64")
            files=head["files"]
            assert len(files)==3 and files[0]==files[2] and files[1][1]<files[0][1]
            for digest,size in files:
                assert len(digest)==64 and bytes.fromhex(digest).hex()==digest
                assert type(size)==int and size>0
            if modules is not None:
                assert [p.w.m.digest(Path(m.__file__)) for m in modules[:2]]==[r[0] for r in files[:2]]
                companion=Path(modules[1].__file__).parent/p.BACKEND
                assert p.w.m.digest(companion)==checked
        assert files[0][0]==checked
        assert first==p.encode(dict(turn=turn,**head,sources=pins,logs=logs))
        for k,n,seed,answer,work,order in plan:
            line=next(lines)
            record=json.loads(line)
            needed,obs=record[5],record[7]
            assert type(needed)==int and needed in (0,1)
            if modules is not None:
                assert needed==p.probe(modules,k,n,seed,data[n],answer,work)
            assert line==p.encode([k,n,seed,answer,work,needed,order,obs])
            key=(turn,k,n)
            assert key not in table
            table[key]=score(order,obs)
            fallback[key]=needed
        assert next(lines,None) is None
    assert len(table)==452
    return head,table,fallback,"".join(hashes)


def groups(stats,needed):
    allkeys=tuple((k,n) for t,k,n in stats if t==1)
    assert len(allkeys)==226
    yield "All",allkeys
    yield "Earlier mixed",tuple(key for key in allkeys if key[0] not in p.w.N)
    yield "Changing data",tuple(key for key in allkeys if key[0] in p.w.N)
    for kind in ("bytes","range","step"):
        yield kind,tuple(key for key in allkeys if p.kind(key[0])==kind)
    for tag in (64,10**6,4*10**6):
        yield "Mixed "+str(tag),tuple(key for key in allkeys if key[1]==tag)
    yield "Eight new data types",tuple(key for key in allkeys if key[1] in p.w.HELD)
    for masks,name in (((0,0),"Small twice"),((1,1),"Retry twice"),((1,0),"Retry pass 1 only"),((0,1),"Retry pass 2 only")):
        selected=tuple(key for key in allkeys if tuple(needed[(t,*key)] for t in (1,2))==masks)
        if selected:
            yield name,selected


def series(stats,keys,clock):
    def val(t,key,name):
        return stats[(t,*key)][name,clock]
    def time(t,name):
        return sum(val(t,key,name) for key in keys)
    def ratio(t,key):
        return val(t,key,"full")/val(t,key,"deferred")
    total=[time(t,"full")/time(t,"deferred") for t in (1,2)]
    means=[time(t,name)/len(keys)/10**6 for t in (1,2) for name in p.NAMES]
    paired=[min(ratio(t,key) for t in (1,2)) for key in keys]
    worst,t,key=min((ratio(t,key),t,key) for t in (1,2) for key in keys)
    return total,means,[sum(v>x for v in paired) for x in (1,1.10,2)],(worst,t,key)


def render(head,stats,needed):
    files=head["files"]
    out=["# Loading the compiler only on demand","",
        f"CPython {head['python']} on macOS {head['os']}, {head['cpu']}. "
        "The [plan](PLAN.md) covers 226 jobs, two passes and three paired observations per method. "
        "Every observation uses a fresh interpreter. The [audit](audit.py) reads the [raw data](measurements).","",
        "| Module | Bytes | SHA-256 |","| --- | ---: | --- |"]
    for label,(digest,size) in zip(("Full","Small","Companion"),files):
        out.append(f"| {label} | {size:,} | `{digest}` |")
    out.extend(["","A retry means the small module failed without its companion. "
                f"There were {sum(v for (t,k,n),v in needed.items() if t==1)} retries in pass one and "
                f"{sum(v for (t,k,n),v in needed.items() if t==2)} in pass two. Both timed modules answered every request.","",
                "A pass requires both panel totals above 1.10 in both turns and all three language totals at or above 0.95. "
                "Ratios divide full time by deferred time. Above one favors deferral.",""])
    panels=list(groups(stats,needed))
    for clock in ("first","process"):
        values=[series(stats,keys,clock)[0] for _,keys in panels]
        passes=min(values[1]+values[2])>1.10 and min(values[3]+values[4]+values[5])>=0.95
        out.append(f"- {clock.capitalize()} clock **"+("pass" if passes else "miss")+"**")
    for clock in CLOCKS:
        out.extend(["","## "+clock.capitalize(),"",
            "Times are milliseconds per job from medians of three. The first clock takes the median of paired "
            "import and call sums. Both counts jobs above each threshold on both passes. Worst is the lowest full "
            "over deferred ratio with the job and pass.","",
            "| Subset | Jobs | Full 1 | Deferred 1 | Full 2 | Deferred 2 | Ratio 1 | Ratio 2 | Both | Both >1.1× | Both >2× | Worst |",
            "| --- |"+" ---: |"*10+" --- |"])
        for label,keys in panels:
            total,means,both,(worst,t,key)=series(stats,keys,clock)
            columns=[label,str(len(keys))]+[f"{d:.6g}" for d in means+total]+list(map(str,both))
            columns.append(f"{worst:.5g} {key[0]} {key[1]} pass {t}")
            out.append("| "+" | ".join(columns)+" |")
    out.extend(["","## Per job","",
        "Each ratio is the lower of the two pass ratios. The retry flags are for passes one and two.","",
        "| Program | Kind | Input | Retry 1 | Retry 2 | First | Import | Call | Process |",
        "| --- | --- | --- |"+" ---: |"*6])
    for k,n in sorted(panels[0][1],key=lambda key:(key[0][0],int(key[0][1:]),str(key[1]))):
        link="../"+p.source(k).relative_to(p.BASE).as_posix() if p.source(k).is_relative_to(p.BASE) else "../../"+p.source(k).relative_to(p.BASE.parent).as_posix()
        cols=[f"[{k}]({link})",p.kind(k),str(n),str(needed[1,k,n]),str(needed[2,k,n])]
        cols.extend(f"{min(series(stats,[(k,n)],clock)[0]):.6g}" for clock in CLOCKS)
        out.append("| "+" | ".join(cols)+" |")
    return "\n".join(out)+"\n"


def main():
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("verify","write","tables"))
    cli.add_argument("--modules",nargs=2,type=Path,metavar=("FULL","DEFERRED"))
    args=cli.parse_args()
    with TemporaryDirectory() as temp:
        modules=None
        if args.modules:
            full,lazy=(path.resolve() for path in args.modules)
            root=Path(temp).resolve()
            p.copyfile(lazy/p.LIB,root/p.LIB)
            modules=[p.load(name,path/p.LIB) for name,path in zip(("complete","deferred","alone"),(full,lazy,root))]
        head,stats,needed,manifest=read(modules)
        for filename,content in (("TABLES.md",render(head,stats,needed)),("measurements.sha256",manifest)):
            path=HERE/filename
            if args.mode=="write":
                path.write_bytes(content.encode("utf-8"))
            else:
                assert path.read_bytes()==content.encode("utf-8")
    print("Verified 2,712 observations over 452 matched requests")


if __name__=="__main__":
    main()
