"""Prepare same-sized synthetic documents and separate published project files."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import json
import runpy
from subprocess import check_output, run, PIPE

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
REV="3617a70449dcf0868e5043d0a63a3b78ac865327"
NAMES=tuple("D G R V AA AE AM AN AS AY BD BH BJ BO BP BQ BT BU BW BY CI CJ CO CR".split())
SIZES=((8,512,8),(64,2048,64),(128,2048,192))
GROUPS=("guides","reports","python","commands")


def published():
    names=check_output(["git","ls-tree","-r","--name-only",REV],cwd=ROOT).decode().splitlines()
    files={
        "guides":[p for p in names if p.startswith("docs/") and p.endswith(".md")],
        "reports":[p for p in names if p.startswith("benchmarks/accelerator/") and p.endswith("/SUMMARY.md")],
        "python":[p for p in names if p.startswith("speedups/") and p.endswith(".py")],
        "commands":[p for p in names if p.startswith("benchmarks/accelerator/") and p.endswith(".go")
                    and ("/cmd/" in p or "/command/" in p and "-command/" in p)]}
    answer={}
    for key in GROUPS:
        paths=sorted(files[key])
        queries=b"".join(f"{REV}:{p}\n".encode() for p in paths)
        raw=run(["git","cat-file","--batch"],cwd=ROOT,input=queries,stdout=PIPE,check=True).stdout
        chunks=[]
        i=0
        for p in paths:
            j=raw.index(b"\n",i)
            _,kind,length=raw[i:j].split()
            assert kind==b"blob"
            i=j+1+int(length)
            chunks.append(raw[j+1:i])
            assert raw[i]==10
            i+=1
        assert i==len(raw)
        answer[key]=tuple(chunks)
    assert [(len(fs),sum(map(len,fs))) for fs in answer.values()]==[
        (58,285879),(71,284441),(78,529323),(36,70165)]
    return answer


def verify(files,words):
    assert type(files) is tuple and type(words) is tuple and len(files)<=16384 and 1<=len(words)<=4096
    assert all(type(f) is bytes and len(f)<=16<<20 for f in files) and sum(map(len,files))<=128<<20
    assert all(type(w) is bytes and 1<=len(w)<=1024 for w in words) and sum(map(len,words))<=256<<10


def oracle(files,words):
    stride=(len(words)+63)//64
    want=[0]*(len(files)*stride)
    for i,data in enumerate(files):
        for j,word in enumerate(words):
            if word in data:
                want[i*stride+j//64] |= 1<<(j%64)
    return want


def stamp(values):
    h=sha256()
    for v in values:
        h.update(len(v).to_bytes(8,"little"))
        h.update(v)
    return h.hexdigest()


def cases():
    for j,key in enumerate(NAMES):
        task=runpy.run_path(str(HERE/"cases"/key/"cases.py"))["cases"]
        batch=list(task(393385+j))
        assert batch==list(task(393385+j)) and 20<=len(batch)<=40,(key,len(batch))
        for k,(files,terms) in enumerate(batch):
            verify(files,terms)
            yield f"{key}/{k}",files,terms
    for n in (1,63,64,65,127,128,129,4096):
        values=tuple((x%256).to_bytes(1,"little") for x in range(n))
        yield f"bits/{n}",(bytes(range(256)),b"",b"\0",bytes(range(255,-1,-1))),values
    yield "empty",(),(b"hit",)
    yield "many documents",(b"test",b"hit",b"",b"testhit")*4096,(b"hit",b"miss")
    yield "long", (b"1"*2048,b"",b"2"*1024), tuple(bytes([k])*1024 for k in range(256))


def initial():
    for i,key in enumerate(NAMES):
        make=runpy.run_path(str(HERE/"applications"/key/"workload.py"))["generate"]
        for j,(n,m,k) in enumerate(SIZES):
            seed=152819+i+100*j
            files,words=make(seed,n,m,k)
            verify(files,words)
            assert (files,words)==make(seed,n,m,k)
            assert len(files)==n and all(len(f)==m for f in files) and len(words)==k,key
            assert len(set(files))>=n//2 and len(set(words))>=k//2,key
            count=sum(any(w in f for f in files) for w in set(words))
            assert 2<=count<=len(set(words))-2,(key,count,k)
            yield "initial",key,key,files,words


def transfer():
    panels=published()
    lists=[]
    for i,key in enumerate(NAMES):
        words=tuple((HERE/"queries"/key/"words.txt").read_bytes().splitlines())
        assert len(set(words))==len(words)==64,key
        assert all(2<=len(w)<=72 and w.strip()==w for w in words)
        files=panels[GROUPS[i//6]]
        presence=[any(w in f for f in files) for w in words]
        assert 4<=sum(presence[:8])<=7 and 32<=sum(presence)<=56,(key,sum(presence))
        lists.append(words)
    every=tuple(dict.fromkeys(w for row in zip(*lists) for w in row))
    assert len(every)>=1024,len(every)
    for i,key in enumerate(NAMES):
        group=GROUPS[i//6]
        files=panels[group]
        nearby=lists[i:]+lists[:i]
        combined=tuple(dict.fromkeys(w for block in nearby for w in block))
        for size in (1,8,64,192):
            yield "transfer",group,key,files,combined[:size]
    for group,files in panels.items():
        yield "transfer",group,"all",files,every[:1024]


def inputs():
    for src in (initial,transfer):
        for kind,group,key,files,words in src():
            verify(files,words)
            yield [kind,group,key,len(words),len(files),sum(map(len,files)),stamp(files),stamp(words)],files,words


def request(label,files,words,order=()):
    def encode(seq):
        return [b64encode(item).decode("ascii") for item in seq]
    return dict(Label=label,Files=encode(files),Words=encode(words),Want=oracle(files,words),Order=order)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    print("Checks",sum(1 for _ in cases()),flush=True)
    print("Initial",sum(1 for _ in initial()),flush=True)
    print("Transfer",sum(1 for _ in transfer()),flush=True)
