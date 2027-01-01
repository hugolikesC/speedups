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
            assert route in (*range(11,19),*range(21,29),*range(31,39),*range(51,59)) and b==n>=16384
    else:
        tag=0 if kind=="step" else 1
        assert route in (tag,tag+4,tag+6,tag+42,tag+44)
        if route in (tag+4,tag+44):
            assert b==n and proofs==1
        if route==tag+42:
            assert c>0 and d>0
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


def repeated(mod):
    tables=0
    for turn in (1,2):
        data={n:base.data(turn,n) for n in base.SIZES}
        first=PARENT/f"skips/measurements/pass-{turn}.jsonl"
        rows=first.read_text().splitlines()[59:]
        assert len(rows)==106
        for row in rows:
            k,n,s,answer,_,_,_=json.loads(row)
            path=base.source(k)
            kind=base.kind(k)
            if k.startswith("l"):
                path=PARENT/"skips/unseen"/(k+".py")
                kind="range" if int(k[1:])<=6 else "bytes"
            expect=tuple(answer) if type(answer)==list else answer
            args=(s,n) if kind=="step" else ("solve",data[n],s) if kind=="bytes" else ("solve",s,n)
            exact(mod,kind,path.read_bytes(),args,expect,n)
            tables+=1
    print("Compared with earlier eight-method samples",tables)


def stress(mod):
    rng=Random(627152)
    cases=0
    seen={}
    def check(src,kind,n,*args):
        nonlocal cases
        ns={}
        exec(src,ns)
        value=ns["f"](*args)
        route,work=exact(mod,kind,src,("f",*args),value,n)
        seen[route]=seen.get(route,0)+1
        cases+=1
        return route,work

    for i in range(200):
        a=rng.randint(-90000,90000)
        b=rng.randint(-95,95)
        d=rng.choice((-1,1))*rng.randint(2,104)
        p=rng.choice((-1,1))*rng.randint(1,50)
        if (d>0)!=(p>0):
            p=-p
        n=rng.randint(600,8600)
        src=f"""def f(a, n):
    total = 0
    spare = 0
    for i in range(n):
        u = a + i * {b}
        v = {d} + i * {p}
        total += u // v
        spare -= u % v
    return total, spare
"""
        check(src,"range",n,a,n)
    for i in range(64):
        n=rng.randint(2000,10000)
        start=rng.randint(-700,700)
        step=rng.randint(-38,38)
        offset=rng.randint(1,8)
        src=f"""def f(x, n):
    for i in range(n):
        x = (x + {step}) % (i + {offset})
    return x
"""
        check(src,"range",n,start,n)

    # All remaining years are represented by independent drift counters.
    # Periods above the interpreted search cap require the native prefix.
    for p in (7789,12707,16381,24989,33001,45007):
        for n in (440777,1000073):
            src=f"""def f(s, n):
    q = s % {p}
    a = 1
    b = 0
    for i in range(n):
        if q < 13:
            a += q
        else:
            b -= 11
        q = (q + 1) % {p}
    return q, a, b
"""
            route,work=check(src,"range",n,111,n)
            # The original straight-line prover can cover whole stretches
            # before a native cycle is sought. Check both contributions.
            assert work[1]+work[2]>n//2,(p,n,route,work)
            mixed=src.replace("q + 1)","q + 2048)")
            r,w=check(mixed,"range",n,111,n)
            assert r==43 and w[2]>n//2,(p,n,r,w)

    # The final counter fits, but a peak in the last translated copy does
    # not. Checking endpoints alone would allow the invalid jump.
    phase=8009
    src=f"""def f(s, n):
    q = 0
    for i in range(n):
        if q == 0:
            s += 100
        elif q == 1:
            s -= 99
        q = (q + 1) % {phase}
    return s
"""
    n=phase*110
    high=(1<<63)-1
    val=high-209
    check(src,"range",n,val,n)
    try:
        mod.run(src,"f",val+1,n)
    except ValueError:
        pass
    else:
        raise AssertionError("missed an intermediate overflow on a long cycle")
    # One bad iteration after the warm-up must fail even when an abstract
    # image of the successful branches would fit in very narrow bounds.
    src="""def f(seed, n):
    stream = seed
    t = 0
    for i in range(n):
        stream = (stream * 48271) % 2147483647
        if i == 87777:
            t = stream // (i - 87777)
    return stream, t
"""
    try:
        mod.run(src,"f",33811,111111)
    except ValueError:
        pass
    else:
        raise AssertionError("division by zero in a compiled suffix")

    for i in range(96):
        n=20000+i
        data=rng.randbytes(n)
        src="""def f(data, s):
    enabled = 0
    total = s
    for x in data:
        if x == 3:
            enabled = 1
        elif x == 90:
            enabled = 0
        total += enabled
    return total, enabled
"""
        check(src,"bytes",n,data,i)

    # A byte remains unknown within the full interval even if the prefix
    # was constant. Signed division and a previous-byte recurrence force
    # the JIT to use its own proven bounds on the real suffix.
    for i in range(48):
        scale=rng.choice((-16,-7,-3,-1,1,5,8,13))
        src=f"""def f(data, s):
    last = s
    lo = s
    k = {scale}
    score = 1
    for x in data:
        d = x - last
        score += d // k + d % k
        if d < lo:
            lo = d
        last = x
    return score, lo, last
"""
        data=bytes([i])*2048+rng.randbytes(65537+i)
        check(src,"bytes",len(data),data,-i)
    for i in range(40):
        src=f"""def f(stream, n):
    z = 0
    total = 0
    for j in range(n):
        stream = (stream * {rng.randint(3,503)} + {i}) % 2147483647
        if stream % 127 > {i}:
            z += 7
        elif z > 0:
            z -= 11
        total += (stream - z) // {rng.choice((-19,-3,4,17))}
    return total, z, stream
"""
        check(src,"range",12043,i+70,12043)
    for tag in (5,43,45,52):
        assert seen.get(tag,0)>0,(tag,seen)
    print("Additional checks",cases,sorted(seen.items()))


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
        repeated(firststep)
        stress(firststep)
    if options.command:
        command(options.command.resolve())
