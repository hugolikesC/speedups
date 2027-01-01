"""Check numeric JSON on full bitmaps and measure complete output allocation."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
from subprocess import run,PIPE
import sys
from tempfile import TemporaryFile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from documents import NAMES,inputs as earlier,oracle,REV
from base64 import b64encode

METHODS=("JSON","Standard",*NAMES)
BLOCKS=7


def inputs():
    for meta,files,words in earlier():
        yield meta,(len(words)+63)//64,oracle(files,words)
    rng=Random(900741)
    for n in (16,64,192,512,1024,4096):
        for d in (0,1,2,3):
            stride=(n+63)//64
            mask=(1<<n)-1
            bits=[]
            for _ in range(48):
                val=rng.getrandbits(n)
                if d==0:
                    val=0
                elif d==1:
                    val&=rng.getrandbits(n)&rng.getrandbits(n)&rng.getrandbits(n)
                elif d==3:
                    val=mask
                bits.extend((val>>(i*64)) & ((1<<64)-1) for i in range(stride))
            digest=sha256(b"".join(x.to_bytes(8,"little") for x in bits)).hexdigest()
            yield ["stress",str(d),"extra",n,48,digest],stride,bits


def request(label,stride,bits):
    rows=[]
    for offset in range(0,len(bits),stride):
        row=[]
        for j,word in enumerate(bits[offset:offset+stride]):
            while word:
                row.append(64*j+(word & -word).bit_length())
                word&=word-1
        rows.append(row)
    answer=(json.dumps(rows,separators=(",",":"))+"\n").encode("ascii")
    return dict(Label=label,Stride=stride,Data=bits,Want=b64encode(answer).decode("ascii"))


def invoke(binary,action,records):
    with TemporaryFile() as data:
        length=0
        for job in records:
            data.write((json.dumps(job,separators=(",",":"))+"\n").encode("ascii"))
            length+=1
        data.seek(0)
        proc=run([str(binary.resolve()),action],stdin=data,stdout=PIPE,check=True)
    lines=proc.stdout.splitlines()
    assert tuple(json.loads(lines[0]))==METHODS
    assert json.loads(lines[-1])==length
    return [json.loads(x) for x in lines[1:-1]]


def plan(turn,labels,items):
    rng=Random(737811)
    jobs=[]
    for i,(meta,files,words) in enumerate(items):
        order=[]
        for _ in range(BLOCKS):
            block=[METHODS.index(k) for k in labels]
            rng.shuffle(block)
            order.extend(block)
        jobs.append((i,meta,order if turn==1 else order[::-1],files,words))
    rng.shuffle(jobs)
    return jobs if turn==1 else jobs[::-1]


def record(binary,dest):
    items=list(inputs())
    assert len(items)==196
    packets=[request(f"job/{i}",s,x) for i,(_,s,x) in enumerate(items)]
    tests=iter(packets)
    failures,=invoke(binary,"check",tests)
    assert set(failures)<=set(NAMES)
    labels=[name for name in METHODS if name not in failures]
    assert len(labels)>=3
    print("Correct",len(labels),"first failures",failures,flush=True)
    if not dest:
        return
    dest.mkdir(exist_ok=True,parents=True)
    for turn in (1,2):
        events=plan(turn,labels,items)
        raw=(dict(packets[i],Order=order) for i,_,order,f,w in events)
        timings=invoke(binary,"time",raw)
        header=dict(turn=turn,source=REV,methods=labels,errors=failures,binary=sha256(binary.read_bytes()).hexdigest(),
                     host=platform.system(),cpu=platform.machine(),blocks=BLOCKS)
        with (dest/f"rows-{turn}.jsonl").open("x",encoding="ascii") as file:
            print(json.dumps(header),file=file)
            for (_,meta,order,*_),values in zip(events,timings,strict=True):
                assert len(order)==len(values) and min(values)>0
                print(json.dumps([meta,values],separators=(",",":")),file=file)
        print("Verified",sum(map(len,timings)),"answers in pass",turn,flush=True)


def replay():
    items=list(inputs())
    assert len(items)==196
    headers=[]
    tables=[]
    for turn in (1,2):
        saved=(HERE/f"measurements/rows-{turn}.jsonl").read_bytes().splitlines()
        head=json.loads(saved[0])
        labels=head["methods"]
        assert head["turn"]==turn and head["source"]==REV and head["blocks"]==BLOCKS
        assert head["host"]=="Darwin" and head["cpu"]=="arm64"
        assert len(bytes.fromhex(head["binary"]))==32
        assert set(head["errors"])<=set(NAMES) and labels==[k for k in METHODS if k not in head["errors"]]
        table={}
        for (_,meta,order,_,_),line in zip(plan(turn,labels,items),saved[1:],strict=True):
            expected,values=json.loads(line)
            assert expected==meta and len(values)==len(order)
            assert all(type(x) is int and x>0 for x in values)
            key=tuple(meta[:4])
            assert key not in table
            table[key]={k:median(t for j,t in zip(order,values) if j==METHODS.index(k)) for k in labels}
        assert len(table)==len(items)
        headers.append(head)
        tables.append(table)
    assert headers[0]==dict(headers[1],turn=1)
    return headers[0],tables


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("binary",type=Path)
    p.add_argument("--dest",type=Path)
    args=p.parse_args()
    record(args.binary,args.dest)
