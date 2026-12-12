#!/usr/bin/env python3
"""Compare byte-preserving selection on generated newline-delimited files."""
import argparse
from array import array
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import platform
from random import Random
import resource
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
import tracemalloc

import scan

NL = b"\n"
LOOPS = {"batch": 1, "small_tail": 16, "wide_tail": 3}


def generate(path, size, seed, terminated):
    """Binary records of variable length, mean close to 96 bytes."""
    rng = Random(seed)
    rows = 0
    pos = 0
    h = sha256()
    with path.open("wb") as out:
        while pos < size:
            n = min(size-pos, rng.randint(24,168))
            mark = pos+n != size or terminated
            data = rng.randbytes(n-int(mark)).replace(NL,b"\0") + (NL if mark else b"")
            out.write(data)
            h.update(data)
            rows += 1
            pos += n
    return rows, h.hexdigest()


def queries(rows, groups, seed):
    rng = Random(seed+1)
    batches = []
    for _ in range(groups):
        batch = []
        for _ in range(8):
            start = rng.randrange(rows)
            batch.append((start,start+rng.randint(1,8)))
        batches.append(batch)
    wide = min(16384,rows//2)
    return {"batch": batches, "small_tail": [[(-128,None)]], "wide_tail": [[(-wide,None)]]}


def result_hash(blocks):
    h = sha256()
    for data in blocks:
        h.update(len(data).to_bytes(8,"little"))
        h.update(data)
    return h.hexdigest()


class SplitPayload:
    """Keep all payload bytes as Python byte strings, with end-marker metadata."""
    def __init__(self, path):
        self.parts = path.read_bytes().split(NL)
        self.terminated = self.parts[-1] == b""
        if self.terminated:
            self.parts.pop()
        self.index_bytes = None

    def read(self, ranges):
        n = len(self.parts)
        out = []
        for q in ranges:
            i,j,_ = slice(*q).indices(n)
            if i >= j:
                out.append(b"")
            else:
                tail = NL if j<n or self.terminated else b""
                out.append(NL.join(self.parts[i:j])+tail)
        return out

    def close(self):
        self.parts.clear()


class Dense:
    """Packed byte positions for every record, with one open file descriptor."""
    def __init__(self, path, kernel):
        self.file = path.open("rb",buffering=0)
        self.identity = scan._identity(self.file)
        size = self.identity[2]
        starts = self.starts = array("Q",[0])
        if kernel:
            for base in range(0,size,scan.WINDOW):
                data = scan._read(self.file,base,min(size-base,scan.WINDOW))
                starts.extend(kernel._dense(data, NL, base))
        elif size:
            with mmap.mmap(self.file.fileno(),0,access=mmap.ACCESS_READ) as mapping:
                pos = 0
                while True:
                    pos = mapping.find(NL,pos)+1
                    if not pos:
                        break
                    starts.append(pos)
        if starts[-1] != size:
            starts.append(size)
        scan._stable(self.file,self.identity)
        self.index_bytes = 8*len(starts)

    def read(self, ranges):
        scan._stable(self.file,self.identity)
        starts = self.starts
        spans = [slice(*q).indices(len(starts)-1) for q in ranges]
        out = [scan._read(self.file,starts[i],starts[j]-starts[i]) for i,j,_ in spans]
        scan._stable(self.file,self.identity)
        return out

    def close(self):
        self.file.close()


def mapped(path, ranges):
    """Advance each mmap cursor monotonically across sorted endpoint requests."""
    with path.open("rb",buffering=0) as f:
        identity = scan._identity(f)
        size = identity[2]
        if not size:
            return [b"" for _ in ranges]
        with mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
            keys = sorted({x for q in ranges for x in q if x is not None})
            offsets = {None:size,0:0}
            pos = found = 0
            for k in keys:
                if k <= 0:
                    continue
                while found < k and pos < size:
                    i = m.find(NL,pos)
                    pos = i+1 if i >= 0 else size
                    found += 1
                offsets[k] = pos
            pos = size-int(m[-1]==10)
            found = 0
            for k in reversed(keys):
                if k >= 0:
                    continue
                while found < -k and pos >= 0:
                    pos = m.rfind(NL,0,pos)
                    found += 1
                offsets[k] = pos+1
            out = [m[offsets[a]:offsets[b]] for a,b in ranges]
        scan._stable(f,identity)
        return out


def reverse_chunks(path, ranges):
    """Read 64 KiB blocks backward, split only the final boundary block."""
    [(a,b)] = ranges
    if b is not None or a >= 0:
        raise ValueError("tail-only baseline")
    need = -a
    chunks = []
    with path.open("rb",buffering=0) as f:
        identity = scan._identity(f)
        pos = identity[2]
        while pos:
            n = min(pos,65536)
            pos -= n
            data = scan._read(f,pos,n)
            if not chunks:
                need += int(data.endswith(NL))
            if need <= 256:
                parts = data.rsplit(NL,need)
                hits = len(parts)-1
            else:
                hits = data.count(NL)
                parts = data.rsplit(NL,need) if hits >= need else None
            if hits >= need:
                start = len(parts[0])+1
                chunks.append(data[start:])
                break
            chunks.append(data)
            need -= hits
        scan._stable(f,identity)
    return [b"".join(reversed(chunks))]


def selection(method, path, kernel):
    if method == "split":
        ix = SplitPayload(path)
    elif method.startswith("dense"):
        ix = Dense(path,kernel)
    elif method.startswith("sparse"):
        ix = scan.Index(path,kernel=kernel)
    else:
        return None
    return ix


def time_trial(method, path, tasks, kernel):
    begin = perf_counter()
    ix = selection(method,path,kernel)
    elapsed = perf_counter()-begin
    if ix:
        read = ix.read
    elif method == "mmap":
        read = lambda q:mapped(path,q)
    elif method == "reverse":
        read = lambda q:reverse_chunks(path,q)
    else:
        def read(q):
            if len(q) == 1 and q[0][0] < 0 and q[0][1] is None:
                return [scan.tail(path,-q[0][0],kernel=kernel)]
            return scan.read_ranges(path,q,kernel=kernel)

    result = {"build_s": elapsed if ix else 0.0, "index_bytes": ix.index_bytes if ix else 0}
    hashes = {}
    for job,groups in tasks.items():
        if job == "batch" and method == "reverse":
            continue
        lookup = 0.0
        codes = []
        loops = LOOPS[job]
        for batch in groups:
            for _ in range(loops):
                before = perf_counter()
                out = read(batch)
                lookup += perf_counter()-before
                codes.append(result_hash(out))
                del out
        result[job+"_s"] = lookup/loops
        hashes[job] = sha256("".join(codes).encode("ascii")).hexdigest()
    if ix:
        ix.close()
    return result,hashes


def worker(config):
    method = config["method"]
    path = Path(config["path"])
    tasks = queries(config["rows"], config["groups"], config["seed"])
    kernel = scan.Native(config["library"]) if method.endswith("-C") else None
    trials = []
    for _ in range(config["repeat"]):
        sample,hashes = time_trial(method,path,tasks,kernel)
        for job,code in hashes.items():
            if code != config["oracle"][job]:
                raise RuntimeError(f"{method} failed {job}")
        trials.append(sample)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    rss = peak if sys.platform == "darwin" else (peak*1024 if sys.platform.startswith("linux") else None)
    # Keep allocation tracing separate from the timed trials and RSS measurement.
    tracemalloc.start()
    check,again = time_trial(method,path,tasks,kernel)
    _,traced = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    if again != hashes or check["index_bytes"] != trials[0]["index_bytes"]:
        raise RuntimeError("unstable result")
    timings = {k:median(t[k] for t in trials) for k in trials[0] if k.endswith("_s")}
    if "batch_s" in timings:
        timings["build_and_batch_s"] = median(t["build_s"]+t["batch_s"] for t in trials)
    return dict(method=method, index_bytes=trials[0]["index_bytes"], traced_peak_bytes=traced,
                rss_peak_bytes=rss, medians=timings, trials=trials)


def report(opts, root):
    path = root/"generated"
    size = 1024*1024*opts.mib
    rows,source = generate(path,size,opts.seed,opts.terminated)
    tasks = queries(rows,opts.groups,opts.seed)
    _,oracle = time_trial("split",path,tasks,None)
    methods = ["split","mmap","reverse","direct","sparse","dense"]
    built = loaded = library = backend = None
    if not opts.python_only:
        t = perf_counter()
        library = str(scan.build(root))
        built = perf_counter()-t
        t = perf_counter()
        backend = scan.Native(library).name
        loaded = perf_counter()-t
        methods += ["direct-C","sparse-C","dense-C"]
    order = list(methods)
    Random(opts.seed+2).shuffle(order)
    results = {}
    for name in order:
        config = dict(method=name,path=str(path),rows=rows,groups=opts.groups,seed=opts.seed,
                      repeat=opts.repeat,oracle=oracle,library=library)
        r = subprocess.run([sys.executable,"-B",str(Path(__file__).resolve()),"--worker"],
                           input=json.dumps(config),text=True,capture_output=True)
        if r.returncode:
            raise RuntimeError(f"worker {name} failed\n{r.stderr}")
        results[name] = json.loads(r.stdout)
        if opts.json:
            print("verified",name,file=sys.stderr,flush=True)
    return dict(schema=1,machine=platform.machine(),os=platform.system(),
                python=platform.python_version(),native=backend,compile_s=built,load_s=loaded,
                source_sha256=source,size_bytes=size,seed=opts.seed,rows=rows,terminated=opts.terminated,
                repeat=opts.repeat,groups=opts.groups,page=scan.PAGE,loops=LOOPS,order=order,hashes=oracle,
                results=[results[m] for m in methods])


def table(output):
    print("Method | Build ms | Batches ms | Build + batches ms | Tail 128 µs | Wide tail ms | Index bytes | Python peak MiB | RSS MiB")
    print("---|---:|---:|---:|---:|---:|---:|---:|---:")
    for row in output["results"]:
        m = row["medians"]
        def duration(key, multiplier=1000):
            return f"{m[key]*multiplier:.3f}" if key in m else "—"
        def mib(k):
            return f"{row[k]/(1024**2):.2f}" if row[k] is not None else "—"
        count = row["index_bytes"]
        print(" | ".join([row["method"],duration("build_s"),duration("batch_s"),
                          duration("build_and_batch_s"),duration("small_tail_s",1e6),
                          duration("wide_tail_s"),f"{count:,}" if count is not None else "payload",
                          mib("traced_peak_bytes"),mib("rss_peak_bytes")]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker",action="store_true",help=argparse.SUPPRESS)
    p.add_argument("--mib",type=int,default=8)
    p.add_argument("--groups",type=int,default=12)
    p.add_argument("--repeat",type=int,default=7)
    p.add_argument("--seed",type=int,default=1023)
    p.add_argument("--terminated",action="store_true")
    p.add_argument("--python-only",action="store_true")
    p.add_argument("--quick",action="store_true")
    p.add_argument("--json",action="store_true")
    p.add_argument("--report",type=Path)
    opts = p.parse_args()
    if opts.worker:
        print(json.dumps(worker(json.load(sys.stdin)),allow_nan=False))
        return
    if opts.report:
        table(json.loads(opts.report.read_bytes()))
        return
    if opts.quick:
        opts.mib,opts.groups,opts.repeat = 1,4,3
    if min(opts.mib,opts.groups,opts.repeat) <= 0:
        p.error("file size, groups and repeats must be positive")
    with TemporaryDirectory(prefix="byte-bench-") as directory:
        output = report(opts,Path(directory))
    if opts.json:
        print(json.dumps(output,indent=2,sort_keys=True,allow_nan=False))
    else:
        table(output)


if __name__ == "__main__":
    main()
