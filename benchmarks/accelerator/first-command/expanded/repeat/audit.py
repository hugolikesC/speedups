"""Balance command order across fresh launches on the previous 48 inputs."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from statistics import mean,median
from subprocess import run,PIPE
import sys
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from launch import inputs,OLD

NEW="005b36b8ec18b13722abed81551b7bee3003735c03186969b4a6da23a2ae2509"
DIGESTS=(OLD,NEW)
BLOCKS=9


def order(turn):
    base=list(inputs("legacy"))
    assert len(base)==48
    tasks=[]
    rng=Random(958139)
    for block in range(BLOCKS):
        jobs=base.copy()
        rng.shuffle(jobs)
        for key,n,_,packet,want in jobs:
            a=rng.randrange(2)
            if turn==2:
                a=1-a
            meta=[block,key,n,sha256(packet).hexdigest(),sha256(want).hexdigest(),a]
            tasks.append((meta,packet,want,(a,1-a,1-a,a)))
    return tasks if turn==1 else tasks[::-1]


def record(old,new,dest):
    programs=[str(old.resolve()),str(new.resolve())]
    assert tuple(sha256(Path(path).read_bytes()).hexdigest() for path in programs)==DIGESTS
    dest.mkdir(parents=True,exist_ok=True)
    for turn in (1,2):
        tasks=order(turn)
        with (dest/f"paired-{turn}.jsonl").open("x",encoding="ascii") as file:
            print(json.dumps([turn,DIGESTS]),file=file)
            for meta,packet,want,versions in tasks:
                times=[]
                for v in versions:
                    cmd=[programs[v],"-"]
                    t=perf_counter_ns()
                    p=run(cmd,input=packet,stdout=PIPE,stderr=PIPE)
                    elapsed=perf_counter_ns()-t
                    assert p.returncode==0 and p.stdout==want and not p.stderr
                    times.append(elapsed)
                print(json.dumps([meta,times],separators=(",",":")),file=file,flush=True)
        print("Verified",len(tasks)*4,"outputs in pass",turn,flush=True)


def read(turn):
    lines=(HERE/"measurements"/f"paired-{turn}.jsonl").read_bytes().splitlines()
    assert json.loads(lines[0])==[turn,list(DIGESTS)]
    data={}
    for (meta,_,_,versions),line in zip(order(turn),lines[1:],strict=True):
        saved,times=json.loads(line)
        assert meta==saved and len(times)==4
        _,key,n,*_=meta
        pair=data.setdefault((n,key),[[],[]])
        for v,t in zip(versions,times):
            assert type(t) is int and t>0
            pair[v].append(t)
    assert len(data)==48 and all(len(x)==18 for pair in data.values() for x in pair)
    return data


def summary(table,n):
    group=[v for (size,k),v in table.items() if size==n]
    assert len(group)==24
    a,b=[[median(v[i]) for v in group] for i in range(2)]
    change=100*(sum(b)/sum(a)-1)
    diff=[100*(y/x-1) for x,y in zip(a,b)]
    wins=sum(x<0 for x in diff)
    ties=sum(x==0 for x in diff)
    tails=[]
    for i in (0,1):
        alltimes=sorted(t for row in group for t in row[i])
        index=(95*len(alltimes)+99)//100-1
        tails.append(alltimes[index]/1e6)
    return [mean(a)/1e6,mean(b)/1e6,change,wins,ties,median(diff),min(diff),max(diff),*tails]


def report():
    data=[read(t) for t in (1,2)]
    details=[]
    ratios=[]
    for n in (1,32):
        for t,table in enumerate(data,1):
            a,b,d,w,tie,mid,lo,hi,p,q=summary(table,n)
            ratios.append(d)
            flag="Yes" if d>5 else "No"
            details.append(f"| {n} | {t} | {a:.3f} | {b:.3f} | {d:+.2f}% | {flag} | "
                           f"{w} / {tie} / {24-w-tie} | {mid:+.2f}% | {lo:+.2f}% to {hi:+.2f}% | {p:.3f} | {q:.3f} |")
    flags=sum(v>5 for v in ratios)
    return "\n".join(["# A second look at the cost of adding two commands","",
        "[Predeclared follow-up](PLAN.md) · [Main comparison](../RESULTS.md) · [Source](audit.py) · [Timings](measurements)","",
        f"Across the four comparisons, {flags} exceeded the 5% slowdown threshold. "
        f"The aggregate changes ranged from {min(ratios):+.2f}% to {max(ratios):+.2f}%. "
        "The first experiment flagged two slowdowns and remains part of the evidence. "
        "The repeat spreads each input across nine blocks and gives each version the same mean launch position.","",
        "Every time below is in milliseconds. A positive change means Packet 1.2 took longer. "
        "The first two times are means of 24 per-input medians from 18 launches each. "
        "The aggregate change uses sums of those medians. The median and range describe the 24 individual changes. "
        "The last two columns give the nearest-rank 95th percentile of all 432 launches for each version in that row.","",
        "| Lines | Pass | 1.1 ms | 1.2 ms | Change | Flag | 1.2 wins / ties / losses | Median change | Range | 1.1 p95 | 1.2 p95 |",
        "| ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |",
        *details,"",
        "All 3,456 launches produced the expected output. The same Apple Silicon Mac and measured binaries "
        "were used. Files could remain in memory. Neither pass establishes equivalent speed on other inputs or machines. "
        "The two new operations are outside this follow-up.","",
        "Use the [1.1 executable](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.1.0) and "
        "[1.2 executable](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.2.0) on Apple Silicon. "
        "From this directory the first command verifies the records using Python alone. The second collects a new set.","",
        "~~~sh","python3 -IBS -bb audit.py verify",
        'python3 -IBS -bb audit.py time --old "$PACKET11" --new "$PACKET12" --dest "$(mktemp -d)"',"~~~",""])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("report","verify","time"))
    for k in ("old","new","dest"):
        p.add_argument("--"+k,type=Path)
    args=p.parse_args()
    if args.action=="time":
        assert args.old and args.new and args.dest
        record(args.old,args.new,args.dest)
    elif args.action=="report":
        print(report(),end="")
    else:
        assert report().encode("utf-8")==(HERE/"RESULTS.md").read_bytes()
        print("Verified 3,456 additional launches")
