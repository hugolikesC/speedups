#!/usr/bin/env python3
"""Frozen byte-search follow-up. Compare the published defaults with native searches.

Run from the shared_search lab, or pass --repo pointing at a full local checkout.
Read-only git archive supplies the public corpus and pinned implementation.
Use --json to retain every measurement or --report FILE to summarize a run.
"""
import argparse
from hashlib import sha256
from io import BytesIO
from itertools import permutations
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import subprocess
import sys
import tarfile
from time import perf_counter_ns
from types import ModuleType

ENGINE = "df10f2f4d103fcb7043e323c74b4738148cfdd09"
ENGINE_HASH = "2ecf29b78c53946fad3489d1bf0ecdea6d016c7240fb7133dfc8a1575a418743"
CORPUS = "e28835cc2b0d0aa1d36b77d0e83bac28f60967a6"
SEED = 98234177
ORDER_SEED = 18257021
SIZES = (4096,65536,524288,2097152)
MARKERS = (b"!", b"WARN", b"status=503", b"trace="+sha256(b"example trace").hexdigest()[:58].encode())
TERMS = (
    b"def ", b"import ", b"return ", b" = ", b"if __name__", b"def main(",
    b"except ValueError", b"raise AssertionError", b"from pathlib import Path",
    b"from collections import deque", b"functools.cache", b"hashlib.sha256",
    b"bisect_left", b"async def ", b"@dataclass(frozen=True)", b"json.dumps(",
    b"perf_counter_ns(", b"unicodedata.normalize(", b"KeyError", b"FileNotFoundError",
    b"memoryview(", b"str.casefold(", b"zip(strict=True)", b"math.isclose(",
)
MODES = ("early","late","central","uniform","absent","frequent")
METHODS = ("front","back","shared")


def archive(root, commit, path):
    """Read only the specified tracked archive, leaving the working tree untouched."""
    raw = subprocess.check_output(["git","--no-optional-locks","-C",str(root),"archive",
                                   "--format=tar",commit,"--",path])
    with tarfile.open(fileobj=BytesIO(raw),mode="r:") as source:
        return sorted((m.name,source.extractfile(m).read()) for m in source
                      if m.isfile() and m.name.endswith(".py"))


def load_inputs(root):
    [(name,source)] = archive(root,ENGINE,"labs/shared_search/covered.py")
    if sha256(source).hexdigest()!=ENGINE_HASH:
        raise ValueError("implementation bytes do not match the published source")
    impl = ModuleType("_frozen_covered")
    sys.modules[impl.__name__] = impl
    exec(compile(source,name,"exec"),impl.__dict__)
    if (impl.LOG.first,impl.LOG.limit,impl.LOG.weights)!=(32768,262144,(1,1)):
        raise ValueError("unexpected byte search defaults")
    files = archive(root,CORPUS,"*.py")
    docs = tuple(data for _,data in files)
    if len(docs)!=387 or sum(map(len,docs))!=3008527:
        raise ValueError("unexpected archive size")
    return impl.contains,docs


def pregenerate():
    """Fix all synthetic token positions before any measurement."""
    rng = Random(SEED)
    groups = []
    for size in SIZES:
        for token in MARKERS:
            starts = size-len(token)+1
            queries = []
            for replica in range(4):
                edge = rng.randrange(starts//20)
                locations = ((edge,), (starts-1-edge,), (rng.randrange(45*starts//100,55*starts//100),),
                             (rng.randrange(starts),), (), tuple(range(rng.randrange(1024),starts,1024)))
                for mode,positions in zip(MODES,locations):
                    queries.append((replica,mode,positions))
            rng.shuffle(queries)
            groups.append((size,token,queries))
    rng.shuffle(groups)
    return groups


def make_log(replica):
    data = bytearray()
    for i in range(max(SIZES)//64):
        j = i+100000*replica
        line = f"seq={j:08d} shard={j%23:02d} status=200 bytes={j*7919%1000000:06d}"
        data.extend(line.encode("ascii").ljust(63)+b"\n")
    return bytes(data)


def place(log,size,token,positions):
    data = bytearray(log[:size])
    for pos in positions:
        data[pos:pos+len(token)] = token
    blob = bytes(data)
    if (len(blob)!=size or blob.count(token)!=len(positions) or
            blob.find(token)!=(positions[0] if positions else -1) or
            blob.rfind(token)!=(positions[-1] if positions else -1)):
        raise ValueError("synthetic placement mismatch")
    return blob


def front(data,token):
    return token in data


def back(data,token):
    return data.rfind(token)>=0


def measure(data,token,loops,methods,rng):
    batch = type(data) is tuple
    expected = tuple(token in d for d in data) if batch else token in data

    def time_one(fn,count):
        if batch:
            start = perf_counter_ns()
            results = tuple(fn(d,token) for d in data)
            elapsed = perf_counter_ns()-start
            if results!=expected:
                raise AssertionError("file answers disagree")
            return elapsed
        start = perf_counter_ns()
        for _ in range(count):
            if fn(data,token) is not expected:
                raise AssertionError("containment answers disagree")
        return (perf_counter_ns()-start)/count

    for fn in methods.values():
        time_one(fn,1)
    orders = list(permutations(METHODS))*2
    rng.shuffle(orders)
    trials = []
    for order in orders:
        trials.append({"order":order,"ns":{k:time_one(methods[k],loops) for k in order}})
    medians = {k:median(r["ns"][k] for r in trials) for k in METHODS}
    return dict(loops=loops,median_ns=medians,trials=trials)


def run(root):
    search,docs = load_inputs(root)
    methods = dict(front=front,back=back,shared=search)
    groups = pregenerate()
    rng = Random(ORDER_SEED)
    logs = tuple(make_log(i) for i in range(4))
    source = b"\n".join(docs)
    synthetic = []
    for size,token,queries in groups:
        # Materialize a complete 24-case size/token group outside its timers.
        blobs = [place(logs[i],size,token,positions) for i,_,positions in queries]
        for blob,(replica,mode,positions) in zip(blobs,queries):
            loops = 32 if size==4096 or mode=="frequent" else (4 if size==65536 else 1)
            result = measure(blob,token,loops,methods,rng)
            synthetic.append(dict(size=size,token=token.decode(),length=len(token),mode=mode,
                                  replica=replica,first=positions[0] if positions else -1,
                                  last=positions[-1] if positions else -1,hits=len(positions),**result))
        del blobs
    packed,individual = [],[]
    for token in TERMS:
        meta = dict(token=token.decode(),first=source.find(token),last=source.rfind(token),
                    hits=source.count(token),matching_files=sum(token in d for d in docs))
        packed.append(dict(**meta,**measure(source,token,3,methods,rng)))
        individual.append(dict(**meta,**measure(docs,token,1,methods,rng)))
    return dict(schema=1,seed=SEED,order_seed=ORDER_SEED,engine=ENGINE,engine_sha256=ENGINE_HASH,
                file_count=len(docs),file_bytes=sum(map(len,docs)),joined_sha256=sha256(source).hexdigest(),
                larger_than_32k=sum(len(x)>32768 for x in docs),largest=max(map(len,docs)),
                corpus=CORPUS,machine=platform.machine(),os=platform.system(),python=platform.python_version(),
                synthetic=synthetic,packed=packed,individual=individual)


def stats(rows,preferred=None):
    x = [row["median_ns"] for row in rows]
    total = {m:sum(t[m] for t in x) for m in METHODS}
    fixed = preferred or min(("front","back"),key=total.get)
    wins = sum(t["shared"]<t[fixed] for t in x)
    worst = max(t["shared"]/t[fixed] for t in x)
    return total,fixed,wins,worst


def table(result):
    def show(label,rows,preferred=None):
        total,fixed,wins,worst = stats(rows,preferred)
        times = [f"{total[k]/1e6:.3f}" for k in METHODS]
        ratio = total[fixed]/total["shared"]
        print(" | ".join([str(label),str(len(rows))]+times+
                         [fixed,str(wins),f"{ratio:.3f}×",f"{worst:.2f}×"]))
    print("Mix | N | Front ms | Back ms | Shared ms | Fixed | Shared wins | Fixed / shared | Worst shared / fixed")
    print("---|---:|---:|---:|---:|---|---:|---:|---:")
    rows = result["synthetic"]
    fixed = stats(rows)[1]
    show("Synthetic",rows)
    for mode in MODES:
        show(mode,[r for r in rows if r["mode"]==mode],fixed)
    for size in SIZES:
        show(f"{size//1024} KiB",[r for r in rows if r["size"]==size],fixed)
    for length in map(len,MARKERS):
        show(f"Token {length} B",[r for r in rows if r["length"]==length],fixed)
    show("Joined Python files",result["packed"])
    show("All individual files",result["individual"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,default=Path(__file__).resolve().parents[2])
    p.add_argument("--report",type=Path,help="read a saved run without Git access")
    p.add_argument("--json",action="store_true")
    opts = p.parse_args()
    if opts.report:
        table(json.loads(opts.report.read_bytes()))
        return
    data = run(opts.repo)
    if opts.json:
        print(json.dumps(data,sort_keys=True,allow_nan=False))
    else:
        table(data)


if __name__=="__main__":
    main()
