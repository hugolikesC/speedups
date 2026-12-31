"""Pick two native range solvers on familiar inputs."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import cases

M=HERE/"measurements"
DEVELOPMENT=M/"development.jsonl"


def verify(binary,seq):
    data=b"".join(cases.packed(item)+b"\n" for item in seq)
    run=subprocess.run([binary],input=data,capture_output=True,timeout=300)
    if run.returncode or run.stderr:
        raise RuntimeError((run.returncode,run.stderr[-350:]))
    return data,run.stdout.splitlines()


def collect(binary,dest):
    if dest.exists():
        raise FileExistsError(dest)
    bench=binary.read_bytes()
    waves=(list(cases.validation()),list(cases.stress()),list(cases.dev()))
    assert [len(w) for w in waves]==[512,192,96]
    records=[]
    counts=[]
    for wave in waves:
        data,output=verify(binary,wave)
        assert len(output)==len(wave)
        for i,(sample,line) in enumerate(zip(wave,output)):
            rec=json.loads(line)
            assert sample["id"]==rec["id"]==i and len(rec["ns"])==len(sample["order"])
            if wave is waves[-1]:
                rec.update(digest=cases.digest(cases.packed(sample)),spec=tuple(cases.dev_specs())[i])
                records.append(rec)
        counts.append(dict(size=len(wave),digest=cases.digest(data)))
        print(len(wave),"problems",flush=True)
    assert binary.read_bytes()==bench
    meta=dict(compiler=subprocess.check_output(["go","version"],text=True).strip(),
              binary=cases.digest(bench),checks=counts)
    with dest.open("xb") as f:
        for row in [meta,*records]:
            f.write(cases.packed(row)+b"\n")


def read(path,inputs=False):
    raw=path.read_bytes().splitlines()
    assert len(raw)==97
    meta=json.loads(raw[0])
    checks=meta["checks"]
    assert [r["size"] for r in checks]==[512,192,96]
    assert len(bytes.fromhex(meta["binary"]))==32
    for r in checks:
        assert len(bytes.fromhex(r["digest"]))==32
    problems=[]
    if inputs:
        problems=list(cases.dev())
        for group,check in zip((cases.validation(),cases.stress(),problems),checks):
            digest=cases.digest(b"".join(cases.packed(t)+b"\n" for t in group))
            assert digest==check["digest"]
    records=[]
    for i,(spec,line) in enumerate(zip(cases.dev_specs(),raw[1:])):
        r=json.loads(line)
        assert r["id"]==i and r["spec"]==list(spec)
        plan=cases.order(i)
        assert len(r["ns"])==len(plan)==60
        assert all(type(v) is int and v>=0 for v in r["ns"])
        assert len(bytes.fromhex(r["digest"]))==32
        if inputs:
            assert cases.digest(cases.packed(problems[i]))==r["digest"]
        r["times"]={k:median(t for a,t in zip(plan,r["ns"]) if k==a) for k in cases.ALL}
        records.append(r)
    return meta,records


def rank(rows):
    return sorted((sum(r["times"][k] for r in rows),k) for k in cases.ALL)


def selection(rows):
    ranking=rank(rows)
    return dict(exact=ranking[0][1],runner=ranking[1][1])


def report(path,inputs=False):
    meta,rows=read(path,inputs)
    ranks=rank(rows)
    chosen=selection(rows)
    a,b=chosen["exact"],chosen["runner"]
    result=["# Development results for native range sums","",
        "[Design](DESIGN.md) · [Recorded timings](measurements/development.jsonl) · [Check](screen.py)","",
        f'The selected solver is [{a}](engines/{a}/README.md) and the general control is '
        f'[{b}](engines/{b}/README.md). The trial compared twelve solvers in five shuffled blocks '
        'per problem on 96 familiar inputs, giving 5,760 calls. Each solver received parsed inputs. '
        'The clock covered one calculation and its local preparation. It excluded command startup, '
        'input parsing and checking results. Equal clock readings count as zero.',"",
        'Before measuring, all solvers had to match the exact answers on 512 regression problems '
        'and 192 extra checks. The trial compared the loop limits and expression trees from both '
        'readers. The rankings below sum the job medians in milliseconds. Each size has 24 jobs.',"",
        f'Build tool was `{meta["compiler"]}`. The trial executable has SHA-256 `{meta["binary"]}`.',"",
        "| Method | Short | Middle | Large | Trillion | Total |",
        "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for total,k in ranks:
        by=[sum(r["times"][k] for r in rows if r["spec"][1]==s) for s in cases.SCALES]
        assert sum(by)==total
        result.append(f"| [{k}](engines/{k}/README.md) | "+" | ".join(f"{v/1e6:.5f}" for v in [*by,total])+" |")
    return "\n".join(result)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("dest",type=Path)
    p.add_argument("--measure",type=Path)
    p.add_argument("--inputs",action="store_true")
    opts=p.parse_args()
    if opts.measure:
        collect(opts.measure.absolute(),opts.dest)
    print(report(opts.dest,opts.inputs),end="")
