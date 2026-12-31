"""Pick a native sum engine and optional checked prefix on familiar inputs."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from statistics import median
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import cases
import stress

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
    waves=(list(cases.validation()),list(stress.jobs()),list(cases.dev(cases.transfer.prepare())))
    assert [len(w) for w in waves]==[612,192,124]
    records=[]
    counts=[]
    for wave in waves:
        data,output=verify(binary,wave)
        assert len(output)==len(wave)
        skipped=Counter()
        for i,(sample,line) in enumerate(zip(wave,output)):
            rec=json.loads(line)
            assert sample["id"]==rec["id"]==i and len(rec["ns"])==len(sample["order"])
            assert set(rec["declined"])<=set(cases.TRY)
            skipped.update(rec["declined"])
            if wave is waves[-1]:
                rec.update(digest=cases.digest(cases.packed(sample)),spec=tuple(cases.dev_specs())[i])
                records.append(rec)
        counts.append(dict(size=len(wave),declined=dict(skipped),digest=cases.digest(data)))
        print(len(wave),"problems",dict(skipped),flush=True)
    assert binary.read_bytes()==bench
    meta=dict(compiler=subprocess.check_output(["go","version"],text=True).strip(),
              binary=cases.digest(bench),checks=counts)
    with dest.open("xb") as f:
        for row in [meta,*records]:
            f.write(cases.packed(row)+b"\n")


def read(path,inputs=False):
    raw=path.read_bytes().splitlines()
    assert len(raw)==125
    meta=json.loads(raw[0])
    checks=meta["checks"]
    assert [r["size"] for r in checks]==[612,192,124]
    assert len(bytes.fromhex(meta["binary"]))==32
    for r in checks:
        assert len(bytes.fromhex(r["digest"]))==32 and set(r["declined"])<=set(cases.TRY)
        assert all(type(t) is int and 0<t<=r["size"] for t in r["declined"].values())
    problems=[]
    if inputs:
        problems=list(cases.dev(cases.transfer.prepare()))
        for group,check in zip((cases.validation(),stress.jobs(),problems),checks):
            digest=cases.digest(b"".join(cases.packed(t)+b"\n" for t in group))
            assert digest==check["digest"]
    records=[]
    skipped=Counter()
    for i,(spec,line) in enumerate(zip(cases.dev_specs(),raw[1:])):
        r=json.loads(line)
        assert r["id"]==i and r["spec"]==list(spec)
        plan=cases.order(i)
        assert len(r["ns"])==len(plan)==120
        assert all(type(v) is int and v>=0 for v in r["ns"])
        assert len(r["declined"])==len(set(r["declined"]))
        assert set(r["declined"])<=set(cases.TRY)
        assert len(bytes.fromhex(r["digest"]))==32
        if inputs:
            assert cases.digest(cases.packed(problems[i]))==r["digest"]
        skipped.update(r["declined"])
        r["times"]={k:median(t for a,t in zip(plan,r["ns"]) if k==a) for k in cases.ALL}
        records.append(r)
    assert skipped==checks[-1]["declined"]
    return meta,records


def rank(rows):
    full=sorted((sum(r["times"][k] for r in rows),k) for k in cases.BIG)
    base=full[0][1]
    checked=sorted((sum(r["times"][k]+(r["times"][base] if k in r["declined"] else 0)
                        for r in rows),k) for k in cases.TRY)
    return full,checked


def selection(rows):
    full,checked=rank(rows)
    use=checked[0][0]*100 <= full[0][0]*95
    return dict(exact=full[0][1],runner=full[1][1],checked=checked[0][1] if use else None)


def report(path,inputs=False):
    meta,rows=read(path,inputs)
    ranks=rank(rows)
    chosen=selection(rows)
    title=chosen["exact"]
    head=chosen["checked"]
    result=[ "# Native calculation screen", "",
        "[Decision rule](DESIGN.md) · [Recorded samples](measurements/development.jsonl) · [Code](screen.py)", "",
        f'The complete method is [{title}](engines/{title}/README.md). '
        + (f'The selected command first tries [{head}](engines/{head}/README.md) and starts {title} on a decline.' if head else
           "The checked path did not save 5% in this comparison. The selected command runs the complete method directly."),
        "", "The trial ran 24 kernels, five interleaved calls each, on each of 124 familiar workloads. "
        "One invocation starts with the parsed expression, normalized edges and rows in memory. The timer "
        "includes planning and calculation. The trial excludes input parsing, process startup, result "
        "printing and verification. Times below sum the medians for the 124 workloads. Each checked "
        "method pays the fastest complete method’s median on any job where it declined. A separate "
        "comparison measures the actual combined first command. Equal timer ticks are recorded as zero.", "",
        f'Build tool was `{meta["compiler"]}`. The development binary has SHA-256 `{meta["binary"]}`.', "",
        "Every complete solver had to return the expected integer on the 612 regression problems, "
        "192 extra arithmetic checks and all familiar jobs. A checked solver must decline or return "
        "the expected integer. Correctness checks precede the timed screen and share no plan across "
        "queries. All rates here are for choosing candidates, with no held-out outcome.", "",
        "| Path | Method | Total ms | Declines on 612 | On 192 | On 124 |",
        "| --- | --- | ---: | ---: | ---: | ---: |"]
    for label,ranking in zip(("Full","Checked"),ranks):
        for t,k in ranking:
            result.append(f"| {label} | [{k}](engines/{k}/README.md) | {t/1e6:.4f} | "
                          +" | ".join(str(r["declined"].get(k,0)) for r in meta["checks"])+" |")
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
