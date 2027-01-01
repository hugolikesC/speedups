"""Use the measured cost of each choice on the first 268 jobs for selection."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from statistics import median
from subprocess import run, PIPE
import sys
from tempfile import TemporaryFile

HERE=Path(__file__).resolve().parent
FURTHER=HERE.parent/"further"
sys.path.insert(0,str(FURTHER))
from compare import inputs as known, replay as known_times, NAMES, BLOCKS

RULES=("Simple","Stride","Trie","Pairs",*NAMES)
TARGETS=("G","Trie","Pairs")


def plan(turn):
    rng=Random(193831)
    jobs=[]
    for i in range(268):
        order=[]
        for _ in range(BLOCKS):
            inds=list(range(len(RULES)))
            rng.shuffle(inds)
            order.extend(inds)
        jobs.append((i,order if turn==1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn==1 else jobs[::-1]


def stamp():
    return [sha256((FURTHER/f"measurements/scan-{turn}.jsonl").read_bytes()).hexdigest()
            for turn in (1,2)]


def record(binary,destination):
    def encode(items):
        return [b64encode(x).decode("ascii") for x in items]
    inputs=list(known())
    assert len(inputs)==268
    destination.mkdir(parents=True,exist_ok=True)
    binary=binary.resolve()
    digest=sha256(binary.read_bytes()).hexdigest()
    for turn in (1,2):
        events=plan(turn)
        with TemporaryFile() as f:
            for i,order in events:
                _,files,terms=inputs[i]
                q=dict(Files=encode(files),Words=encode(terms),Order=order)
                f.write((json.dumps(q,separators=(",",":"))+"\n").encode("ascii"))
            f.seek(0)
            result=run([binary],stdin=f,stdout=PIPE,check=True)
        lines=result.stdout.splitlines()
        assert tuple(json.loads(lines[0]))==RULES and json.loads(lines[-1])==len(events)
        with (destination/f"select-{turn}.jsonl").open("x",encoding="ascii") as output:
            print(json.dumps(dict(turn=turn,rules=RULES,binary=digest,source=stamp(),blocks=BLOCKS)),file=output)
            for (i,order),line in zip(events,lines[1:-1],strict=True):
                choices,times=json.loads(line)
                print(json.dumps([inputs[i][0],choices,times],separators=(",",":")),file=output)
    assert digest==sha256(binary.read_bytes()).hexdigest()


def select(folder=HERE/"measurements"):
    # Rebuild and check the earlier timing tables against the original inputs.
    _,tables=known_times()
    previous=(FURTHER/"measurements/scan-1.jsonl").read_bytes().splitlines()
    import compare
    indexes=compare.plan(1,compare.METHODS,[(None,None,None)]*268)
    meta={i:json.loads(line)[0] for (i,*_),line in zip(indexes,previous[1:],strict=True)}
    assert len(meta)==268
    choices={}
    errors={}
    sums=[]
    headers=[]
    for turn,table in enumerate(tables,1):
        lines=(folder/f"select-{turn}.jsonl").read_bytes().splitlines()
        head=json.loads(lines[0])
        assert head["turn"]==turn and head["source"]==stamp() and head["blocks"]==BLOCKS
        assert len(bytes.fromhex(head["binary"]))==32 and tuple(head["rules"])==RULES
        headers.append(head)
        totals={key:[0,0,0,0,0] for key in RULES}
        for (i,order),line in zip(plan(turn),lines[1:],strict=True):
            tag,picks,times=json.loads(line)
            assert tag==meta[i] and len(picks)==len(RULES) and len(order)==len(times)
            assert all(type(x) is int and x>=0 for x in times)
            assert picks[:4]==[int(tag[3]>=256),0,1,2]
            costs=table[tuple(tag[:4])]
            for j,(rule,choice) in enumerate(zip(RULES,picks)):
                assert type(choice) is int and -1<=choice<=2
                if choice==-1 or choices.setdefault((i,rule),choice)!=choice:
                    errors.setdefault(rule,i)
                    continue
                duration=median(v for k,v in zip(order,times) if k==j)
                row=totals[rule]
                row[0]+=duration+costs[TARGETS[choice]]
                row[1]+=duration
                row[2+choice]+=1
        sums.append(totals)
    assert headers[0]==dict(headers[1],turn=1)
    order=sorted((k for k in RULES if k not in errors),key=lambda k:sums[0][k][0])
    lower=[sum(min(r[k] for k in TARGETS) for r in t.values()) for t in tables]
    return order,sums,lower,errors


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("binary",type=Path)
    p.add_argument("dest",type=Path)
    args=p.parse_args()
    record(args.binary,args.dest)
    order,sums,lower,errors=select(args.dest)
    print("Selected",order[0],"excluded",errors,"minimum",lower)
    for k in dict.fromkeys([*order[:5],*RULES[:4]]):
        print(k,sums[0][k],sums[1][k])
