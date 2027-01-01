"""Check every method first. Then compare successful methods in shuffled blocks."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from random import Random
from shutil import copyfile
from statistics import median
from subprocess import PIPE,run
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import expressions
import prices
from expressions import NAMES,SETS,canonical,digest

SECTIONS={"poly":("solvers","readers","polynomial"),"rate":("rates","solvers","pricing"),
          "split":("structure","separators","structure")}
BLOCKS=7


def corpus(key):
    if key=="poly":
        return list(expressions.rows())
    if key=="rate":
        return list(prices.rows())
    import segments
    return list(segments.rows())


def sources(key,series=False):
    base=HERE/SECTIONS[key][0]
    yield HERE/"runner.go"
    if series:
        yield HERE/"precision"/"sequence.go"
    for code in NAMES:
        yield base/(key+"_"+code+".go")


def source_digest(key,series=False):
    return digest([[p.name,sha256(p.read_bytes()).hexdigest()] for p in sources(key,series)])


def build(key,dest,series=False):
    _,table,kind=SECTIONS[key]
    with TemporaryDirectory() as tmp:
        base=Path(tmp)
        for src in sources(key,series):
            copyfile(src,base/src.name)
        if series:
            driver=base/"runner.go"
            text=driver.read_text()
            old="elapsed, reason := c.sample(index)"
            assert text.count(old)==1
            driver.write_text(text.replace(old,"elapsed, reason := c.sequence(index)"))
        entries=",".join(key+code for code in NAMES)
        (base/"list.go").write_text(f"package main\nfunc init() {{ {table}=[]"+kind+"{"+entries+"} }\n")
        (base/"go.mod").write_text("module speedups.local/measurement/"+key+"\n\ngo 1.23.0\n")
        env=dict(os.environ,GOTOOLCHAIN="local",GOPROXY="off",CGO_ENABLED="0")
        run(["go","vet","."],cwd=base,env=env,check=True)
        run(["go","build","-trimpath","-buildvcs=false","-ldflags=-s -w -buildid=",
             "-o",str(dest.resolve()),"."],cwd=base,env=env,check=True)


def call(binary,cases,screen):
    inputs=canonical(dict(Cases=cases,Screen=screen))
    out=run([str(binary.resolve())],input=inputs,stdout=PIPE,check=True)
    return json.loads(out.stdout)


def check(binary,rows):
    data=call(binary,rows,True)
    errors={}
    for number,info in data["Failures"].items():
        i,reason=info.split(" ",1)
        row=rows[int(i)]
        errors[NAMES[int(number)]]=[int(i),row["Group"],row["Label"],reason]
    return errors,data["Runtime"],data["Platform"]


def schedule(rows,accepted,turn):
    rng=Random(17351677)
    jobs=[]
    for i,row in enumerate(rows):
        if row["Group"]=="check":
            continue
        order=[]
        for _ in range(BLOCKS):
            block=[NAMES.index(k) for k in accepted]
            rng.shuffle(block)
            order.extend(block)
        jobs.append((i,order if turn==1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn==1 else jobs[::-1]


def record(key,binary,dest,screen_only,series=False):
    rows=corpus(key)
    errors,version,platform=check(binary,rows)
    accepted=[k for k in NAMES if k not in errors]
    print(key,dict(Counter(r["Group"] for r in rows)),"accepted",len(accepted),
          "exclusions",errors,flush=True)
    if screen_only:
        return
    assert len(accepted)>=2,"insufficient alternatives"
    for turn in (1,2):
        jobs=schedule(rows,accepted,turn)
        data=call(binary,[dict(rows[i],Order=order) for i,order in jobs],False)
        assert (version,platform)==(data["Runtime"],data["Platform"]) and data["Failures"]=={}
        meta=dict(key=key,turn=turn,version=version,platform=platform,errors=errors,rows=digest(rows),
                  binary=sha256(binary.read_bytes()).hexdigest(),sources=source_digest(key,series),methods=accepted)
        if series:
            meta["per_sample"]=64
        with (dest/f"{key}-{turn}.jsonl").open("xb") as stream:
            stream.write(canonical(meta)+b"\n")
            for (i,order),times in zip(jobs,data["Times"],strict=True):
                assert len(order)==len(times) and all(t>=0 for t in times)
                stream.write(canonical([i,digest(rows[i]),times])+b"\n")
        print(key,"pass",turn,len(jobs)*len(accepted)*BLOCKS,"checked observations",flush=True)


def replay(key,rows,turn,series=False):
    directory=HERE/"precision" if series else HERE
    lines=(directory/"measurements"/f"{key}-{turn}.jsonl").read_bytes().splitlines()
    meta=json.loads(lines[0])
    assert meta["turn"]==turn and meta["key"]==key and meta["rows"]==digest(rows)
    assert meta["platform"]=="darwin/arm64" and meta["version"].startswith("go1.")
    assert meta.get("per_sample",1)==(64 if series else 1)
    assert meta["sources"]==source_digest(key,series) and len(bytes.fromhex(meta["binary"]))==32
    for code,(i,group,label,reason) in meta["errors"].items():
        assert code in NAMES and group==rows[i]["Group"] and label==rows[i]["Label"] and reason
    assert meta["methods"]==[k for k in NAMES if k not in meta["errors"]]
    jobs=schedule(rows,meta["methods"],turn)
    output={label:{} for label in SETS}
    for (i,order),line in zip(jobs,lines[1:],strict=True):
        index,stamp,times=json.loads(line)
        assert index==i and digest(rows[i])==stamp
        assert len(times)==len(order) and all(type(t) is int and t>=0 for t in times)
        values={k:[] for k in meta["methods"]}
        for m,t in zip(order,times):
            values[NAMES[m]].append(t)
        # The single-call clock can return zero. Keep those samples in full.
        assert all(len(x)==BLOCKS for x in values.values())
        group=output[rows[i]["Group"]]
        assert i not in group
        group[i]={k:median(x) for k,x in values.items()}
    return meta,output


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    ap=ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","check","record"))
    ap.add_argument("section",choices=tuple(SECTIONS))
    ap.add_argument("directory",type=Path)
    ap.add_argument("--dest",type=Path)
    ap.add_argument("--series",action="store_true",help="higher-resolution 64-call samples")
    args=ap.parse_args()
    args.directory.mkdir(parents=True,exist_ok=True)
    program=args.directory/(args.section+("-series" if args.series else ""))
    if args.action=="build":
        build(args.section,program,args.series)
    else:
        if args.action=="record":
            assert args.dest is not None
            args.dest.mkdir(parents=True,exist_ok=True)
        record(args.section,program,args.dest,args.action=="check",args.series)
