#!/usr/bin/env python3
"""Compare batched, indexed and native record selection with a split oracle."""
import argparse
from io import BytesIO
from itertools import accumulate, product
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory

import scan

if not __debug__:
    raise RuntimeError("run this check with assertions enabled")


def records(data, delim):
    pieces = data.split(delim)
    return [p+delim for p in pieces[:-1]] + ([pieces[-1]] if pieces[-1] else [])


def rejected(kind, fn):
    try:
        fn()
    except kind:
        return
    raise AssertionError(f"expected {kind.__name__}")


def exercise(path, data, delim, page, kernel, rng):
    rows = records(data, delim)
    n = len(rows)
    assert b"".join(rows) == data
    starts = list(accumulate(map(len, rows), initial=0))
    points = (None,-2**80,-n-1,-n,-2,-1,0,1,2,n-1,n,n+1,2**80)
    queries = [(None,None),(1,-1),(-3,None),(0,1),(-1,0),(-1,0),
               (0,0),(n,1),(-2**80,2**80),(-1,-1)]
    queries += [(rng.choice(points),rng.choice(points)) for _ in range(10)]
    queries += [(rng.randint(-n-1,n+1),rng.randint(-n-1,n+1)) for _ in range(10)]
    expected = [b"".join(rows[a:b]) for a,b in queries]
    bounds = []
    for a,b in queries:
        left,right,_ = slice(a,b).indices(n)
        bounds.append((starts[left],starts[max(left,right)]))
    with scan.Index(path,delim,page=page,kernel=kernel) as ix:
        assert len(ix) == n, (data[:64],delim,page,len(ix),n)
        assert ix.bounds(queries) == bounds
        assert ix.read(queries) == expected
        assert ix.read([]) == []
        assert ix[-3:] == expected[2]
        if n:
            assert ix[-1] == rows[-1] and ix[0] == rows[0]
        rejected(IndexError,lambda: ix[n])
        rejected(IndexError,lambda: ix[-n-1])
        rejected(ValueError,lambda: ix[::2])
    batch = scan.read_ranges(path,queries,delim,window=page,kernel=kernel)
    assert batch == expected, (data[:64],delim,page)
    k = rng.randint(0,n+1)
    want = b"".join(rows[-k:]) if k else b""
    assert scan.tail(path,k,delim,window=page,kernel=kernel) == want


def small(path, kernels, quick):
    rng = Random(24071)
    cases = 0
    for length in range(5 if quick else 8):
        for word in product(b"ab", repeat=length):
            data = bytes(word)
            path.write_bytes(data)
            for delim in (b"a",b"b",b"aa",b"ab",b"aba",b"bab",b"bb",b"aaba"):
                page = 1+(cases//2)%7
                exercise(path,data,delim,page,kernels[cases%len(kernels)],rng)
                cases += 1
    print(f"PASS {cases} exhaustive word and delimiter pairs")


def fuzz(path, kernels, quick):
    rng = Random(84569)
    choices = (b"\0",b"\xff",b"\r\n",b"\n",b"\x00\xff\x00",b"xyxyx",b":::",
               b"\xe2\x80\xa8",b"XYZ",b"a"*58+b"b")
    widths = (1,2,3,7,15,16,17,31,64,129,511,1024,4096,4080,4097)
    m = 28 if quick else 160
    for case in range(m):
        delim = choices[case%len(choices)]
        page = widths[(case//2)%len(widths)]
        data = bytearray()
        for _ in range(rng.randint(1,110)):
            data.extend(rng.randbytes(rng.randrange(0,19)))
            data.extend(delim*rng.randint(0,5))
            data.extend(delim[:rng.randrange(0,len(delim))])
        if case%2:
            data.extend(delim)
        data = bytes(data)
        path.write_bytes(data)
        for kernel in kernels:
            exercise(path,data,delim,page,kernel,rng)
    for delim in (b"\n", b"aa", b"ababa", b"abcdef", b"\r\n"):
        for page in (7,31,127,256):
            for cut in range(1,len(delim)+1):
                data = (b"z"*(page-cut)+delim)*3 + delim*75 + b"zzz"+delim
                path.write_bytes(data)
                exercise(path,data,delim,page,kernels[cut%len(kernels)],rng)
    print(f"PASS {m} binary fuzz inputs and explicit cross-page and overlapping delimiters")


def native_checks(kernel):
    lengths = (0,1,2,7,15,16,17,63,64,65,127,128,129,254,255,256,257,511,512,
               1023,1024,1025,4079,4080,4081,4095,4096,4097,8159,8160,8161,16385)
    for n in lengths:
        for d in (b"\x00",b"\xff",b"q"):
            for data in (d*n,(d+b"x"*6)*(n//7)+b"x"*(n%7),b"x"*n):
                hits = [i+1 for i,v in enumerate(data) if v == d[0]]
                assert kernel._count(data,d) == len(hits)
                assert list(kernel._dense(data,d,1234)) == [1234+i for i in hits]
                for rank in (1,3,4,5,32,64,255,256,len(hits)//2,len(hits)-1,len(hits)):
                    if 1 <= rank <= len(hits):
                        assert kernel._select(data,d,0,rank) == hits[rank-1]
                rejected(scan.FileChanged,lambda:kernel._select(data,d,0,len(hits)+1))
    print("PASS vector tails, 255-vector accumulators and dense offsets for",kernel.name)


class ShortWriter(BytesIO):
    def write(self, data):
        return super().write(data[:13])


def long_records(path, kernels):
    d = b"\x00"
    big = b"x"*(scan.WINDOW+917)
    path.write_bytes(d+big+d*2+big)
    for kernel in kernels:
        with scan.Index(path,d,kernel=kernel) as ix:
            assert len(ix) == 4
            assert ix.index_bytes == 8*((ix.size+ix.page-1)//ix.page)
            assert ix[1:3] == big+d*2
            out = ShortWriter()
            assert ix.copy((1,3),out,chunk=341) == len(big)+2
            assert out.getvalue() == big+d*2
            assert ix.copy((3,1),out) == 0
        assert scan.tail(path,1,d,kernel=kernel) == big
        assert scan.read_ranges(path,[(-2,-1),(1,2),(0,1)],d,kernel=kernel) == [d,big+d,d]
    print("PASS sparse index memory and multi-window giant records with short writes")


def errors(path):
    path.write_bytes(b"one\ntwo\n")
    rejected(ValueError,lambda:scan.tail(path,-1))
    rejected(ValueError,lambda:scan.Index(path,page=0))
    rejected(ValueError,lambda:scan.Index(path,delimiter=b""))
    rejected(ValueError,lambda:scan.read_ranges(path,[(0,1)],delimiter="\n"))
    rejected(ValueError,lambda:scan.read_ranges(path,[slice(0,5,-1)]))
    assert scan.tail(path,0) == b""
    with scan.Index(path) as ix:
        with path.open("ab") as f:
            f.write(b"three")
        rejected(scan.FileChanged,lambda:ix[:])
    with scan.Index(path) as ix:
        path.write_bytes(b"")
        rejected(scan.FileChanged,lambda:ix.bounds([(0,1)]))
    print("PASS invalid arguments, empty tail and stale index detection")


def cli(path):
    path.write_bytes(b"one\n\ntwo\xff")
    def call(*args):
        return subprocess.check_output([sys.executable,"-B",scan.__file__,str(path),*args])
    assert call("--tail","1") == b"two\xff"
    assert call("--slice","1","2","--slice","-1","end") == b"\ntwo\xff"
    assert call("--indexed","--slice","-1","end","--slice","0","1") == b"two\xffone\n"
    assert call("--indexed","--delimiter-hex","0a0a","--page","1","--tail","1") == b"two\xff"
    print("PASS command-line tail, reordered ranges and binary delimiters")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--python-only",action="store_true")
    p.add_argument("--quick",action="store_true")
    opts = p.parse_args()
    with TemporaryDirectory(prefix="scan-test-") as tmp:
        path = Path(tmp)/"generated"
        kernels = [None]
        if not opts.python_only:
            for portable in (False,True):
                kernel = scan.Native(scan.build(tmp,portable=portable))
                native_checks(kernel)
                kernels.append(kernel)
        small(path,kernels,opts.quick)
        fuzz(path,kernels,opts.quick)
        long_records(path,kernels)
        errors(path)
        cli(path)
    print("PASS all checks")


if __name__ == "__main__":
    main()
