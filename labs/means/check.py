#!/usr/bin/env python3
"""Offline differential and interruption tests for the fixed-point mean."""
import argparse
from decimal import Decimal, localcontext
from hashlib import sha256
import json
from math import isqrt
from pathlib import Path
from tempfile import TemporaryDirectory
import mean

if not __debug__:
    raise RuntimeError("Use Python with assertions enabled")


def decode(path):
    raw = path.read_bytes()
    k = len(raw)//2
    return tuple(int.from_bytes(x, "little") for x in (raw[:k], raw[k:]))


def encode(path, bits, a, b):
    path.write_bytes(a.to_bytes(bits//8,"little")+b.to_bytes(bits//8,"little"))


def directed(a, b, e, steps):
    """True mean enclosed by directed arithmetic on an extra 64-bit grid."""
    x = u = a << 64
    y = v = b << 64
    for _ in range(steps):
        odd = e % 2
        lower = isqrt((x*y) >> odd)
        upper = 1+isqrt((-((-u*v) >> odd))-1)
        x, u = (x+(y >> e))//2, (u-((-v) >> e)+1)//2
        e //= 2
        y, v = lower, upper
        if e == 1:
            y, v, e = y//2, (v+1)//2, 0
        assert x <= u and y <= v
    assert e == 0
    return min(x,y), max(u,v)


def exact_steps(a,b,e):
    for i in range(161):
        if e == 0 and abs(a-b) < 1 << 192:
            return i,a,b
        a,b = (a+(b >> e))//2, isqrt((a*b) >> (e%2))
        e //= 2
        if e == 1:
            b,e = b//2,0
    raise AssertionError("reference did not converge")


def quick(exe,root,bits,shift,a,b):
    src = root/"in"
    encode(src,bits,a,b)
    params = dict(bits=bits,shift=shift,start=0,stop=160,limit=mean.DEFAULT_LIMIT)
    out = {}
    for mode in ("9","10","verify","full"):
        p = root/mode
        meta = mean.stage(exe,src,p,mode=mode,**params)
        assert meta["converged"] and meta["shift"] == 0
        out[mode] = (meta["round"],*decode(p))
    assert out["9"] == out["10"] == out["verify"]
    assert out["full"] == exact_steps(a,b,shift)
    i,x,y = out["9"]
    lo,hi = directed(a,b,shift,i)
    assert (x-mean.ERROR) << 64 <= lo <= hi <= (x+mean.ERROR) << 64
    assert abs(x-y) < 1 << 192


def boundaries(exe,root):
    bits = 2048
    s = 1 << bits
    w = 1 << (bits//4)
    alternating = sum(0xaaaaaaaaaaaaaaaa << i for i in range(0,bits,64))
    cases = [(s-1,s-1), (s//2,s//2), (s//2,s-1), (s-1,s//2),
             (s-1,s-2), (s//2,s//2+(1 << 192)-1),
             (s//2,s//2+(1 << 192)), (s-1,s-w),
             (alternating,s//2+w**3), (s-w**2,s-w**3),
             (s//2+1,s//2+2), (s-1-w**2,s//2+w**2-1)]
    for a,b in cases:
        quick(exe,root,bits,0,a,b)
    shifts = (1,2,3,4,5,6,7,31,63,64,65,127,128,129,513,2047,2048,2049,
              65535,65536,65537,(1<<30)-1,1<<30)
    for i,e in enumerate(shifts):
        mean.synthetic(root/"random",bits,i)
        quick(exe,root,bits,e,*decode(root/"random"))
    print("PASS",len(cases)+len(shifts),"boundary and shift cases with independent integer intervals")


def grids(exe,root,scales):
    for bits in scales:
        src = root/"operands"
        mean.synthetic(src,bits,1907)
        files = []
        for mode in ("9","10","verify","full"):
            dst = root/f"mean-{mode}"
            r = mean.stage(exe,src,dst,bits=bits,shift=1<<30,start=0,
                           stop=160,mode=mode,limit=mean.DEFAULT_LIMIT)
            assert r["converged"] and not r["shift"]
            files.append((mean.digest(dst),r["round"]))
        assert files[0] == files[1] == files[2]
        fast = decode(root/"mean-9")[0]
        whole = decode(root/"mean-full")[0]
        assert abs(whole-fast) < 2*mean.ERROR
        if bits == scales[0]:
            lo,hi = directed(*decode(src),1<<30,files[0][1])
            assert (fast-mean.ERROR)<<64 <= lo <= hi <= (fast+mean.ERROR)<<64
        print("PASS grid",bits,"rounds",files[0][1],"split SHA256",files[0][0],flush=True)


def rejected(action,exc=ValueError):
    try:
        action()
    except exc:
        return
    raise AssertionError("expected a rejected request")


def recovery(exe,root):
    src = root/"source"
    bits = 12288
    shift = 65539
    mean.synthetic(src,bits,3)
    work = root/"recovery"
    def run(**overrides):
        p = dict(bits=bits,shift=shift,every=3)
        p.update(overrides)
        return mean.solve(exe,src,work,**p)
    # Force allocation failures both before and after a saved update.
    rejected(lambda:run(limit=1),MemoryError)
    assert json.loads((work/"checkpoint.json").read_bytes())["state"]["slot"] is None
    saved = run(through=4,resume=True)["checkpoint"]
    mf = work/"checkpoint.json"
    good = mf.read_bytes()
    rejected(lambda:run(limit=4096,resume=True),MemoryError)
    assert mf.read_bytes()==good
    rejected(lambda:run(shift=shift+1,resume=True))
    rejected(lambda:run(mode="full",resume=True))
    rejected(lambda:run(through=3,resume=True))
    rejected(lambda:run(bits=bits+256,resume=True))
    original = src.read_bytes()
    src.write_bytes(bytes([original[0]^1])+original[1:])
    rejected(lambda:run(resume=True))
    src.write_bytes(original)
    mf.write_bytes(good[:-1])
    rejected(lambda:run(resume=True))
    altered = dict(saved,shift=saved["shift"]+1)
    mf.write_bytes(mean.encode({"state":altered,"sha256":sha256(mean.encode(altered)).hexdigest()}))
    rejected(lambda:run(resume=True))
    mf.write_bytes(good)
    active = work/f"state-{saved['slot']}.bin"
    original = active.read_bytes()
    for malformed in (original[:-1],bytes([original[0]^1])+original[1:]):
        active.write_bytes(malformed)
        rejected(lambda:run(resume=True))
    active.write_bytes(original)
    # A stopped transaction can have an arbitrary inactive slot.
    (work/f"state-{1-saved['slot']}.bin").write_bytes(b"interrupted write")
    again = run(resume=True,mode="10",through=13,every=5)
    assert again["checkpoint"]["round"]==13
    done = run(resume=True,mode="9",every=4)
    assert run(resume=True)["segments"]==[]
    ref = mean.solve(exe,src,root/"direct",bits=bits,shift=shift,every=160)
    assert done["result"] == ref["result"]
    assert done["checkpoint"]["state_sha256"] == ref["checkpoint"]["state_sha256"]
    assert done["checkpoint"]["round"] == ref["checkpoint"]["round"]
    # Do not assert an exact floor when the guard interval straddles a boundary.
    encode(src,bits,1<<(bits-1),1<<(bits-1))
    equal = mean.solve(exe,src,root/"equal",bits=bits,shift=0)
    assert equal["checkpoint"]["round"]==0
    assert equal["result"]["floor_deltas"] == [-1,0]
    assert not equal["result"]["floor_certified"]
    print("PASS interrupted writes, allocation failures, checksums, changed inputs, cross-method resume")


def integers(exe):
    for a,b in [(0,10),(5,5),(1,2),(7,203),(8,2**81+193),(2**201-3,1)]:
        digits=96
        lo,hi = mean.integer_interval(a,b,digits,engine=exe)
        assert lo==hi
        if a==0:
            assert lo==0
            continue
        with localcontext() as ctx:
            ctx.prec=240
            x,y=Decimal(a),Decimal(b)
            for _ in range(48):
                x,y=(x+y)/2,(x*y).sqrt()
            assert int((1<<digits)*x)==lo==int((1<<digits)*y)
    print("PASS integer API against independent high-precision Decimal checks")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine",type=Path)
    parser.add_argument("--quick",action="store_true",help="run only the first scaled grid")
    opts=parser.parse_args()
    with TemporaryDirectory(prefix="mean-check-") as temp:
        root=Path(temp)
        exe=opts.engine.resolve() if opts.engine else mean.build(root)
        boundaries(exe,root)
        recovery(exe,root)
        integers(exe)
        grids(exe,root,[12288] if opts.quick else [12288,24576,98304,393216])
    print("PASS all checks")


if __name__=="__main__":
    main()
