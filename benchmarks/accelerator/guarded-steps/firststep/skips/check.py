"""Check the faster routes against literal Python, including unsafe-to-skip cases."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
from runpy import run_path
from subprocess import run, PIPE
from tempfile import TemporaryDirectory
import json
import sys

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent
sys.path.insert(0,str(PARENT))
import experiment as base


def ensure(kind,route,counts,n):
    assert type(route) is int and len(counts)==5
    assert all(type(x) is int and x>=0 for x in counts)
    a,b,c,d,proofs=counts
    assert a+b+c+d==n and proofs<=32
    if kind=="bytes":
        assert proofs==0
        if route==2:
            assert a==n<=256
        elif route==3:
            assert a+d==n and a in (0,128,1024,2048) and n>256
        elif route==8:
            assert a+c==n and a in (128,1024,2048) and n>=65536
        elif route==9:
            assert b==0 and n>=4096 and c>=n-n//8
        else:
            assert route in (*range(11,19),*range(21,29),*range(31,39)) and b==n>=16384
    else:
        tag=0 if kind=="step" else 1
        assert route in (tag,tag+4,tag+6)
        if route==tag+4:
            assert b==n and proofs==1
        if route==tag+6:
            assert c>=512 and a>=64


def exact(mod,kind,source,args,expected,n):
    method=mod.step_report if kind=="step" else mod.report
    result,route,counts=method(source,*args)
    ensure(kind,route,counts,n)
    assert type(result) is type(expected) and result==expected,(kind,result,expected,n)
    return route,counts


def historical(mod):
    # The reference audit for 0.1.0 separately replays both trusted functions.
    cases=0
    for t in (1,2):
        raw={n:base.data(t,n) for n in base.SIZES}
        path=PARENT/f"measurements/pass-{t}.jsonl"
        if not path.is_file():
            raise FileNotFoundError("use a complete source checkout including "+str(path))
        rows=path.read_text().splitlines()[1+len(base.ALL):]
        for row,job in zip(rows,base.plan(t),strict=True):
            k,n,seed,value,_,order,_=json.loads(row)
            assert (k,n,seed,order)==job
            expected=tuple(value) if type(value)==list else value
            kind=base.kind(k)
            args=(seed,n) if kind=="step" else ("solve",raw[n],seed) if kind=="bytes" else ("solve",seed,n)
            exact(mod,kind,base.source(k).read_bytes(),args,expected,n)
            cases+=1
    assert cases==208
    print("Retained first answers",cases)


def examples(mod):
    library=run_path(str(PARENT/"test.py"))
    library["check_api"](mod)
    rng=Random(72651)
    root=base.ROOT
    ordinary=base.LOOPS.parent
    groups={"step":(root/"programs",base.NATIVE.parent/"transfer",base.NATIVE/"applications",
                    base.ENGINE/"unseen"),
            "range":(ordinary/"applications",base.LOOPS/"unseen"),
            "bytes":(base.BYTES/"examples",base.BYTES/"unseen")}
    total=0
    for kind,folders in groups.items():
        for file in library["files"](*folders):
            ns={"__file__":str(file),"__name__":"example"}
            source=file.read_bytes()
            exec(compile(source,str(file),"exec"),ns)
            for n in (0,1,257,20001):
                seed=rng.randrange(1,99999999)
                if kind=="step":
                    expected=ns["initial"](seed)
                    for _ in range(n):
                        expected=ns["step"](*expected)
                    args=(seed,n)
                else:
                    inputs=(rng.randbytes(n),seed) if kind=="bytes" else (seed,n)
                    expected=ns["solve"](*inputs)
                    args=("solve",*inputs)
                exact(mod,kind,source,args,expected,n)
                call=mod.step if kind=="step" else mod.run
                library["validate"](call(source.decode("ascii"),*args),expected)
                total+=2
    assert total==816
    print("Development calls",total)


def generated(mod):
    rng=Random(85982294)
    routes={}
    def compare(src,kind,*args):
        ns={}
        exec(src,ns)
        expected=ns["f"](*args)
        n=len(args[0]) if kind=="bytes" else args[-1]
        route,_=exact(mod,kind,src,("f",*args),expected,n)
        routes[route]=routes.get(route,0)+1
    for i in range(480):
        n=rng.randint(49,4096)
        step=rng.randint(-61,61)
        den=rng.choice((-1,1))*rng.randint(1,261)
        start=rng.randint(-50000,50000)
        src=f"""def f(a, n):
    q = 9
    r = 13
    for i in range(n):
        x = a + i * {step}
        q += x // {den}
        r -= x % {den}
    return q, r
"""
        compare(src,"range",start,n)
    for i in range(48):
        n=rng.randint(100100,102000) if i<12 else rng.randint(12000,24000)
        period=rng.randint(257,1680)
        src=f"""def f(a, n):
    x = a % {period}
    high = 0
    low = 0
    for i in range(n):
        if x < {period//3}:
            high += x + 1
        else:
            low -= x
        x = (x + 1) % {period}
    return x, high, low
"""
        compare(src,"range",rng.randrange(4000),n)
    for i in range(128):
        lo=rng.randrange(256)
        hi=min(255,lo+rng.randint(0,11))
        src=f"""def f(data, seed):
    s = seed
    peak = seed
    for x in data:
        if x >= {lo} and x <= {hi}:
            s += x - 111
            if s > peak:
                peak = s
    return s, peak
"""
        data=rng.randbytes(5000+97*i)
        if i%11==0:
            data+=bytes([lo])*len(data)
        compare(src,"bytes",data,i)
    # A quiescent prefix is insufficient. A single exceptional byte at
    # the end must still take effect. In the saturated case a skip is valid.
    src="""def f(data, seed):
    best = seed
    for x in data:
        if x > best:
            best = x
    return best
"""
    for i in (0,1,17,127,128,255):
        for j in (0,127,128,1024,2048,65535,65536,99003):
            compare(src,"bytes",bytes([1])*j+b"\xff"+bytes(100000-j),i)
    # A gap resets the finite control, including a gap crossing a word boundary.
    src="""def f(data, seed):
    s = 0
    hits = seed
    for x in data:
        if x == 0:
            s = 1
        elif x == 255 and s == 1:
            hits += 2
            s = 0
        else:
            hits += 1
            s = 0
    return hits, s
"""
    for shift in range(16):
        compare(src,"bytes",b"X"*shift+(b"\0\xff\0Y\xff"+b"Z"*99)*256+b"\0",shift)
    for tag in (5,7,8,9,32):
        assert routes.get(tag,0)>0,(tag,routes)
    print("Generated comparisons",sum(routes.values()),sorted(routes.items()))


def invalid(mod):
    low=-(1<<63)
    high=(1<<63)-1
    def fail(call,*args):
        try:
            call(*args)
        except ValueError:
            return
        raise AssertionError("expected rejected arithmetic")
    # Values return to their initial level. An intermediate is out of range.
    for initial,term in ((high,"127 - i"),(low,"i - 127")):
        src=f"def f(v, n):\n    for i in range(n):\n        v += ({term}) // 2\n    return v\n"
        fail(mod.run,src,"f",initial,255)
    pattern="""def f(v, n):
    pos = 0
    for i in range(n):
        if pos == 0:
            v += 2
        else:
            v -= 1
        pos = 1 - pos
    return v
"""
    fail(mod.run,pattern,"f",high-6000,12000)
    for expr in ("1 // (255 - x)","seed + 1"):
        src=f"""def f(data, seed):
    v = 0
    for x in data:
        if x == 255:
            v = {expr}
    return v
"""
        # A speculative error outside the real input must not escape.
        zeros=bytes(100000)
        assert mod.run(src,"f",zeros,high)==0
        fail(mod.run,src,"f",zeros+b"\xff",high)
    # The first byte after the last probe sees the actual state. A failing
    # speculative successor must not poison a successful prefix or tail.
    src="""def f(data, seed):
    v = seed
    for b in data:
        v = (v + b) % 257 + 1 // (255 - b)
    return v
"""
    prefix=b"\1"+bytes(2047)
    tail=bytes(63487)
    assert mod.report(src,"f",prefix+b"\2"+tail,0)==(3,3,(2048,0,0,len(tail)+1,0))
    fail(mod.run,src,"f",prefix+b"\xff"+tail,0)
    print("Unsafe skips refused, speculative errors did not escape")


def command(binary):
    with TemporaryDirectory() as d:
        data=Path(d)/"feed"
        data.write_bytes(b"abbaabbb-a")
        rows=[(["range",base.LOOPS/"fees.py","fee","1000000","7"],b"9999700"),
              (["bytes",PARENT/"marks.py","records",data,"98"],b"(5, 2)"),
              (["step",base.ENGINE/"distribution/position.py","1","1000000"],b"(1000000000000, 2000001)")]
        for args,expected in rows:
            r=run([binary,"--report",*args],stdout=PIPE,stderr=PIPE,check=True)
            meta,answer=r.stdout.splitlines()
            assert len(meta.split())==6 and answer==expected and not r.stderr
        for args in ([],["range"],["step","x"],["bytes",data,"records",data,"99999999999999999999"]):
            r=run([binary,*args],stdout=PIPE,stderr=PIPE)
            assert r.returncode!=0 and not r.stdout and r.stderr
    print("Standalone examples and incorrect invocations checked")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path)
    cli.add_argument("--command",type=Path)
    cli.add_argument("--quick",action="store_true")
    options=cli.parse_args()
    directory=options.folder.resolve()
    sys.path.insert(0,str(directory))
    import firststep
    assert Path(firststep.__file__).resolve().parent==directory
    print(sys.version.split()[0])
    examples(firststep)
    invalid(firststep)
    if not options.quick:
        historical(firststep)
        generated(firststep)
    if options.command:
        command(options.command.resolve())
