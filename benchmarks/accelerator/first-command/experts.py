"""Follow up with a new paired control using the same 72 problems."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import audit
from audit import l


def measure(turn,program,python,dest):
    assert l.digest(program.read_bytes())==l.KEY
    assert l.manifest()==(HERE/"RESERVED.txt").read_text().strip()
    ids=l.order(turn)
    jobs=list(l.specs())
    meta=dict(turn=turn,apps=l.manifest("specialists"),program=l.KEY,runtime=l.runtime(python))
    with TemporaryDirectory() as tmp,dest.open("xb") as f:
        f.write(l.packed(meta)+b"\n")
        path=Path(tmp)/"job.json"
        for rank,i in enumerate(ids):
            spec=jobs[i]
            family=spec[0]
            record,raw,answer,expr,example=l.inputs(i,spec,False)
            code=HERE/"specialists"/example.parent.relative_to(HERE/"new")/"specialist.py"
            path.write_bytes(raw)
            jobspec={"C":[program,family,*([expr] if expr else []),path],
                     "X":[python,"-I","-B",HERE/"expert_child.py",family,code,path]}
            seq=l.sequence(i+1000,turn,"CX")
            ns=[l.timed(jobspec[k],answer,i,k) for k in seq]
            assert path.read_bytes()==raw
            f.write(l.packed(dict(job=record,sequence=seq,ns=ns))+b"\n")
            f.flush()
            print(rank+1,i,family,flush=True)
    assert l.digest(program.read_bytes())==l.KEY


def check(turn):
    meta,base=audit.read(turn)
    raw=(audit.M/f"expert-{turn}.jsonl").read_bytes().splitlines()
    assert len(raw)==73
    m=json.loads(raw[0])
    assert m["turn"]==turn and m["program"]==l.KEY
    assert all(m["runtime"][k]==meta[k] for k in m["runtime"])
    assert m["apps"]==l.manifest("specialists")
    rows={}
    for i,line in zip(l.order(turn),raw[1:]):
        r=json.loads(line)
        assert r["job"]==base[i]["job"] and i not in rows
        seq=l.sequence(i+1000,turn,"CX")
        assert r["sequence"]==seq and len(seq)==len(r["ns"])==10
        assert all(type(x) is int and x>0 for x in r["ns"])
        r["t"]={k:median(t for m,t in zip(seq,r["ns"]) if m==k) for k in "CX"}
        rows[i]=r
    return [rows[i] for i in range(72)]


def report():
    both=[check(1),check(2)]
    assert all(x["sequence"]==y["sequence"][::-1] for x,y in zip(*both))
    ratios=" and ".join(f'{audit.stats(rows,"X")[0]:.3f}×' for rows in both)
    lines=["# A comparison with 24 tailored Python programs","",
           "[Original timing](RESULTS.md) · [Follow-up code](experts.py) · [First pass](measurements/expert-1.jsonl) · "
           "[Second pass](measurements/expert-2.jsonl)","",
           f"On the same 72 jobs, the application-specific Python programs took {ratios} as long overall as the combined command. "
           "Each specialist knows its own formula or update pattern. It receives the input data without having to read a formula. "
           "Each program still pays for a fresh process. This comparison includes interpreter startup and file conversion.","",
           "This follow-up reuses all problems from the original comparison. It is a separate paired measurement with 1,440 "
           "new launches. It provides no additional unseen inputs. Each row compares sums of five-run job medians measured "
           "together. A ratio above one favors the combined command. Pass two reverses both orders.","",
           "| Pass | Group | Jobs | Combined ms | Specialist ms | Ratio | Wins | Ties | Losses | Low | High |",
           "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for t,rows in enumerate(both,1):
        for label in ("all",*l.FAMILIES,*l.SCALES):
            g=audit.subset(rows,label)
            ratio,w,tie,loss,lo,hi,a,b=audit.stats(g,"X")
            lines.append(f"| {t} | {label} | {len(g)} | {a/1e6:.3f} | {b/1e6:.3f} | {ratio:.3f}× | {w} | "
                         f"{tie} | {loss} | {lo:.3f}× | {hi:.3f}× |")
    lines.extend(["","## Medians by job in milliseconds","",
                  "| Family | Control | Scale | C first | X first | C second | X second |",
                  "| --- | --- | --- | ---: | ---: | ---: | ---: |"])
    for x,y in zip(*both):
        j=x["job"]
        family,name=j["family"],j["name"]
        link=f"specialists/q{13+l.FAMILIES.index(family)}/{name}/README.md"
        values=[f'{row["t"][k]/1e6:.3f}' for row in (x,y) for k in "CX"]
        lines.append(f'| {family} | [{name}]({link}) | {j["scale"]} | '+" | ".join(values)+" |")
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("measure","report","verify"))
    p.add_argument("--turn",type=int,choices=(1,2))
    p.add_argument("--program",type=Path)
    p.add_argument("--python",type=Path)
    p.add_argument("--dest",type=Path)
    opts=p.parse_args()
    if opts.mode=="measure":
        measure(opts.turn,opts.program.absolute(),opts.python.absolute(),opts.dest)
    elif opts.mode=="verify":
        assert report().encode()==(HERE/"EXPERTS.md").read_bytes()
        print("Verified 1,440 follow-up commands")
    else:
        print(report(),end="")
