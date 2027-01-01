"""Compare the one-file extension to trusted Python reference functions."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
NATIVE=ROOT/"first-process/native"
ENGINE=NATIVE/"hybrid"
LOOPS=ENGINE/"binding/ordinary"
BYTES=ROOT/"bytes"


def files(*dirs):
    return [p for d in dirs for p in sorted(d.glob("*.py"))]


def validate(got,value):
    assert type(got) is type(value) and got==value,(got,value)
    if isinstance(got,tuple):
        assert got and all(type(x) is int for x in got)
    else:
        assert type(got) is int


def check_api(mod):
    fee=(LOOPS/"command/fees.py").read_bytes()
    sample=(BYTES/"examples/i2.py").read_bytes()
    rule="def initial(seed):\n    return seed,\ndef step(x):\n    return x+3,\n"
    noargs="def f():\n    v = 0\n    for i in range(4):\n        v += i\n    return v,\n"
    class Number(int):
        def __index__(self):
            raise AssertionError("no coercion")
    class Text(str):
        pass
    class Buffer(bytes):
        pass

    assert mod.run(noargs,"f")== (6,)
    assert mod.run(fee,"fee",0,7)==0
    assert mod.run(fee.decode(),"fee",10,7)==70
    assert mod.report(fee,"fee",1_000_000,7)==(9_999_700,1,(262,999738,0,0,4))
    assert mod.step(rule,10,7000)==(21010,)
    assert mod.step(rule,-(1<<63),0)==(-(1<<63),)
    assert mod.run(sample,"solve",b"\0\n",2)==(0,1,0)
    letters=','.join(f"n{i}" for i in range(16))
    source=f"def f({letters}):\n    for i in range(1):\n        n0 += 1\n    return {letters}\n"
    assert mod.run(source,"f",*range(16))==(1,*range(1,16))
    bad=[
        (TypeError,mod.run,()),(TypeError,mod.step,(rule,)),
        (TypeError,mod.run,(None,"fee",1,2)),(TypeError,mod.run,(fee,b"fee",1,2)),
        (TypeError,mod.run,(Text(noargs),"f")),(TypeError,mod.run,(Buffer(fee),"fee",1,2)),
        (TypeError,mod.run,(fee,Text("fee"),1,2)),(TypeError,mod.run,(fee,"fee",True,2)),
        (TypeError,mod.run,(fee,"fee",1.0,2)),(TypeError,mod.run,(fee,"fee",Number(2),2)),
        (TypeError,mod.run,(sample,"solve",bytearray(b"a"),1)),
        (TypeError,mod.run,(sample,"solve",b"")), (TypeError,mod.run,(sample,"solve",b"",False)),
        (TypeError,mod.step,(rule,1,False)),(TypeError,mod.step,(rule,1,None)),
        (ValueError,mod.run,("","f")),(ValueError,mod.run,("x"*131073,"f")),
        (ValueError,mod.run,(fee,"")),(ValueError,mod.run,(fee,"a"*129)),
        (ValueError,mod.run,(b"\xff","f")),(ValueError,mod.run,(b"\0","f")),
        (ValueError,mod.run,("\ud800","f")),(ValueError,mod.run,(noargs,"f\0a")),
        (ValueError,mod.run,(fee,"fee",1,1<<63)),(ValueError,mod.run,(fee,"fee",-1-(1<<63),0)),
        (ValueError,mod.run,(fee,"fee",2,(1<<63)-1)),(ValueError,mod.run,(source,"f",*range(17))),
        (ValueError,mod.run,(fee,"other",1,2)),(ValueError,mod.run,(sample,"solve",1,2)),
        (ValueError,mod.report,(noargs+"\fdef f():\n    return 20\n","f")),
        (ValueError,mod.step,(rule,0,-1)),(ValueError,mod.step,(rule,0,100_000_001)),
        (ValueError,mod.step,(rule,(1<<63)-1,1)),(ValueError,mod.step,(rule,0,1<<100)),
        (ValueError,mod.step_report,(b"bad",1,1))]
    for error,fn,args in bad:
        try:
            fn(*args)
        except error:
            continue
        raise AssertionError((fn,args))
    print("API examples passed and",len(bad),"invalid calls refused")


def verify(mod):
    rules=files(ROOT/"programs",NATIVE.parent/"transfer",NATIVE/"applications",ENGINE/"unseen")
    ranges=files(LOOPS/"applications",LOOPS/"command/unseen")
    streams=files(BYTES/"examples",BYTES/"unseen")
    assert (len(rules),len(ranges),len(streams))==(54,24,24)
    checks=0
    rng=Random(5166321)
    for family,paths in enumerate((rules,ranges,streams)):
        for path in paths:
            ns={"__file__":str(path),"__name__":"bench"}
            source=path.read_bytes()
            exec(compile(source,str(path),"exec"),ns)
            for n in (0,1,257,20001):
                seed=rng.randrange(1,99999999)
                if family==0:
                    args=(seed,n)
                    initial=ns["initial"](seed)
                    expected=initial
                    for _ in range(n):
                        expected=ns["step"](*expected)
                    validate(ns["control"](initial,n),expected)
                    call,detail=mod.step,mod.step_report
                else:
                    data=rng.randbytes(n) if family==2 else None
                    params=(data,seed) if family==2 else (seed,n)
                    expected=ns["solve"](*params)
                    validate(ns["control"](*params),expected)
                    args=("solve",*params)
                    call,detail=mod.run,mod.report
                value,route,work=detail(source,*args)
                validate(value,expected)
                validate(call(source.decode("ascii"),*args),expected)
                assert type(route) is int and type(work) is tuple and len(work)==5
                assert all(type(x) is int and x>=0 for x in work)
                assert sum(work[:4])==n and work[-1]<=32,(path,n,work)
                if family==2:
                    assert route in (2,3,*range(11,19),*range(21,29))
                    assert work[0 if route==2 else 3 if route==3 else 1]==n
                    assert work[4]==0
                else:
                    assert route==family
                checks+=2
    print(sys.version.split()[0],len(rules)+len(ranges)+len(streams),"files",checks,"exact calls")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("directory",type=Path)
    a=cli.parse_args()
    folder=a.directory.resolve()
    sys.path.insert(0,str(folder))
    import firststep
    assert Path(firststep.__file__).resolve().parent==folder
    check_api(firststep)
    verify(firststep)
