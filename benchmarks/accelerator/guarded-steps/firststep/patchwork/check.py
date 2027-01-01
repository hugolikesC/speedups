"""Check exact changes to repeated streams, including late errors and damaged inputs."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
from runpy import run_path
import json
import sys

HERE=Path(__file__).resolve().parent
SEGMENTS=HERE.parent/"segments"
CHILD=run_path(str(SEGMENTS/"check.py"))
base=CHILD["base"]


def ensure(kind,route,work,n):
    if route not in (62,63):
        CHILD["ensure"](kind,route,work,n)
        return
    assert kind=="bytes" and n>=65536
    assert type(route) is int and len(work)==5 and all(type(i) is int and i>=0 for i in work)
    seen,table,skipped,native,proofs=work
    assert seen+skipped+native==n and table==0 and 1<=proofs<=32
    assert (proofs==1)==(route==62)
    assert seen>0 and skipped>0 and (not native or native>2048)


def repeat_checks(mod):
    rng=Random(3321198)
    cases=0
    hits={}
    def check(src,data,seed):
        nonlocal cases
        ns={}
        exec(src,ns)
        expected=ns["f"](data,seed)
        got,route,counts=mod.report(src,"f",data,seed)
        assert got==expected and type(got)==type(expected),(cases,seed,len(data),expected,got)
        ensure("bytes",route,counts,len(data))
        hits[route]=hits.get(route,0)+1
        cases+=1
        return route,counts
    area="""def f(data, seed):
    pos = seed
    total = 0
    for x in data:
        pos += x - 127
        total += pos
    return pos, total
"""
    state="""def f(data, seed):
    pos = seed
    for x in data:
        pos = (pos + x) % 11
    return pos
"""
    cross="""def f(data, seed):
    pos = seed
    up = 0
    for x in data:
        pos += x
        if pos > 100000:
            up += x
    return up, pos
"""
    flip="""def f(data, seed):
    pos = seed
    moves = 0
    for x in data:
        if x < 100:
            pos = 1 - pos
        moves += pos
    return moves, pos
"""
    # The running sum is quadratic in the number of copies.
    for p in (1,2,3,7,13,31,127,256,509,997,1024):
        word=rng.randbytes(p)
        for h,t in ((0,0),(23,5),(179,8371),(8192,13)):
            v=rng.randbytes(h)+word*(100000//p)+rng.randbytes(t)
            route,counts=check(area,v,833)
            assert route in (62,63) and counts[2]>70000,(p,h,t,route,counts)
            if t>2048:
                assert counts[3]>0
            broken=bytearray(v)
            broken[29001]^=1
            check(area,bytes(broken),833)
    assert check(state,b"\x01"*100000,187)[0]==62
    assert check(flip,b"\x01"*100000,1)[0]==62
    assert check(cross,b"\x01"*240000,1)[0] not in (62,63)
    # Hints before a guard change never determine the returned value.
    for _ in range(60):
        p=rng.randrange(1,81)
        h=rng.randrange(0,170)
        t=rng.randrange(0,12100)
        v=rng.randbytes(h)+rng.randbytes(p)*(rng.randrange(70000,121000)//p)+rng.randbytes(t)
        check(rng.choice([area,state,cross,flip]),v,rng.randrange(2))
    # Several short, very long, incomplete and nonperiodic inputs.
    for n in (0,1,2,1024,8192,65535,65536,65537,1234567):
        for v in (bytes(n),rng.randbytes(n),(b"ABCD"*n)[:n]):
            check(area,v,0)
    print("Independent byte comparisons",cases,sorted(hits.items()))


def pieces(mod):
    rng=Random(4148194)
    tests=0
    accepted=0
    multiple=0
    src="""def f(data, seed):
    x = seed
    total = 0
    for v in data:
        x += v - 110
        total += x
    return x, total
"""
    ns={}
    exec(src,ns)
    def verify(data,require=False):
        nonlocal tests,accepted,multiple
        expected=ns["f"](data,1071)
        value,route,work=mod.report(src,"f",data,1071)
        assert value==expected
        ensure("bytes",route,work,len(data))
        tests+=1
        accepted+=route in (62,63)
        multiple+=route==63
        if require:
            assert route==63 and work[2]>len(data)*9//10,(len(data),route,work)
    for width in (1,2,3,5,17,47,181):
        row=rng.randbytes(width)
        original=(row*(1000000//width+1))[:1000000]
        for edits in ((371993,),(20001,510313,921103),(8191,8192,100000,100001,990990)):
            changed=bytearray(original)
            for i in edits:
                changed[i]^=1
            verify(bytes(changed),require=width<=47 and len(edits)==1)
        verify(original[:170001]+rng.randbytes(30000)+original[200001:])
    for _ in range(44):
        data=bytearray(rng.randbytes(rng.randrange(70)))
        for _ in range(rng.randrange(2,10)):
            row=rng.randbytes(rng.randrange(1,145))
            data+=row*rng.randrange(250,830)
            data+=rng.randbytes(rng.randrange(120))
        verify(bytes(data))
    for n in (65535,65536,65537,1000000):
        verify(rng.randbytes(n))
    print("Segmented comparisons",tests,"using skips",accepted,"multiple",multiple)
    assert tests==76 and multiple>=6
    # A first region ends successfully. Different real data after the
    # boundary must affect the next region and can cause a late exception.
    src="""def f(data, seed):
    x = seed
    total = 0
    for v in data:
        x += v
        total += 42 // (200000 - x)
    return x, total
"""
    for v in (1,2):
        data=bytes(150000)+bytes([v])*250000
        try:
            mod.report(src,"f",data,0)
        except ValueError:
            pass
        else:
            raise AssertionError("skipped a division by zero beyond a transition")


def failures(mod):
    def fail(src,data,seed):
        for f in (mod.run,mod.report):
            try:
                f(src,"f",data,seed)
            except ValueError:
                continue
            raise AssertionError("unreported arithmetic error")
    src="""def f(data, seed):
    pos = seed
    for x in data:
        if x == 2:
            pos += 2
        else:
            pos -= 1
    return pos
"""
    last=(1<<63)-1
    tape=b"\x02\x01"*50000
    assert mod.run(src,"f",tape,last-50001)==last-1
    fail(src,tape,last-50000)
    for op in ("1 // (pos - seed)","seed + 1"):
        code=f"""def f(data, seed):
    pos = 0
    for x in data:
        if x == 255:
            pos = {op}
        pos += 1
    return pos
"""
        pre=bytes(93001)
        v=last if op=="seed + 1" else len(pre)
        assert mod.run(code,"f",pre,v)==len(pre)
        for tail in (0,1,2048,4001):
            fail(code,pre+b"\xff"+bytes(tail),v)
    code="""def f(data, seed):
    pos = seed
    for x in data:
        z = 19 // (pos - 90000)
        pos += x
    return pos
"""
    assert mod.run(code,"f",b"\x01"*90000,0)==90000
    fail(code,b"\x01"*90001,0)
    print("Intermediate overflow, late branch and division failures preserved")


def replay(mod):
    # Reuse the previous generator and its resolved inputs without rebinding
    # this file as its check module.
    previous=run_path(str(SEGMENTS/"trial.py"))
    seen=0
    for t in (1,2):
        data={n:base.data(t,n) for n in base.SIZES}
        path=SEGMENTS/f"measurements/pass-{t}.jsonl"
        records=path.read_text().splitlines()[len(previous["ALL"])+1:]
        assert len(records)==len(previous["plan"](t))==94
        for line,job in zip(records,previous["plan"](t)):
            k,n,s,answer,_,order,_=json.loads(line)
            assert (k,n,s,order)==job
            src=previous["source"](k).read_bytes()
            kind=previous["kind"](k)
            if kind=="step":
                result,r,c=mod.step_report(src,s,n)
            elif kind=="range":
                result,r,c=mod.report(src,"solve",s,n)
            else:
                result,r,c=mod.report(src,"solve",data[n],s)
            ensure(kind,r,c,n)
            expected=tuple(answer) if type(answer)==list else answer
            assert result==expected and type(result)==type(expected)
            seen+=1
    print("Retained earlier answers",seen)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("directory",type=Path)
    cli.add_argument("--command",type=Path)
    cli.add_argument("--quick",action="store_true")
    args=cli.parse_args()
    sys.path.insert(0,str(args.directory.resolve()))
    import firststep
    assert Path(firststep.__file__).resolve().parent==args.directory.resolve()
    print(sys.version.split()[0])
    CHILD["examples"](firststep)
    failures(firststep)
    if not args.quick:
        repeat_checks(firststep)
        pieces(firststep)
        replay(firststep)
    if args.command:
        CHILD["command"](args.command.resolve())
