"""Check tables, native arithmetic and refusals against small trusted Python programs."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
from subprocess import run, PIPE
from tempfile import TemporaryDirectory
from textwrap import indent

HERE=Path(__file__).resolve().parent
LO,HI=-(1<<63),(1<<63)-1


def function(pre,body,returns):
    return ("def solve(data, seed):\n"+indent(pre,"    ")+"\n    for x in data:\n"+
            indent(body,"        ")+"\n    return "+returns+"\n")


def generated(rng):
    test=rng.choice(("x % 11 < 5","x != 11 and x != 57","x // 32 == 3 or x < 10",
                     "x >= 201","not (x == 77)"))
    change=rng.choice(("x - 100","x * x","1","x // -3","(x - 70) % -17","x if x < 45 else -1"))
    other=rng.choice(("1","x // 5","seed % 37 - x","x * 2"))
    k=rng.randrange(6)
    pre="a = seed % 23 - 40\nb = 7\np = seed % 2"
    if k==0:
        body=f"if {test}:\n    a += {change}\nelse:\n    b -= {other}"
    elif k==1:
        body=f"if p == 0:\n    a += {change}\nelse:\n    b -= {other}\nif {test}:\n    p = 1 - p"
    elif k==2:
        body=f"if p != 34 and p != 13:\n    a += {change}\nelse:\n    b -= {other}\np = x"
    elif k==3:
        body=f"if {test}:\n    b = x - p\np = x\na += b"
    elif k==4:
        body=f"if {test}:\n    a += {change}\nif a > b:\n    b = a\np += 1"
    else:
        body=f"if p == x:\n    a -= {change}\nb += {other}\np = x"
    return function(pre,body,"a, b, p")


def check(exe,cases):
    rng=Random(888931)
    seen={}
    exact=refused=0
    with TemporaryDirectory() as d:
        f=Path(d)/"scan.py"
        data=Path(d)/"input.bin"

        def invoke(source,raw,seed,mode,expected=None,bad=False):
            nonlocal exact,refused
            f.write_bytes(source.encode("ascii"))
            data.write_bytes(raw)
            flags=["--native"] if mode=="forced" else []
            p=run([exe,"--report",*flags,f,"solve",data,str(seed)],stdout=PIPE,stderr=PIPE)
            if bad:
                assert p.returncode==1 and not p.stdout and p.stderr.startswith(b"bytestep:"),(
                    source,p.returncode,p.stdout,p.stderr)
                refused+=1
                return
            ns={}
            exec(source,ns)
            answer=ns["solve"](raw,seed)
            if "control" in ns:
                assert ns["control"](raw,seed)==answer
            assert not p.returncode and not p.stderr,(source,p.stderr)
            first,sep,out=p.stdout.partition(b"\n")
            assert sep and out==(repr(answer)+"\n").encode("ascii"),(source,out,answer)
            method,n=first.decode("ascii").split()
            assert int(n)==len(raw)
            assert method in {"native","direct",*(m+str(j) for m in ("table-","sparse-") for j in range(1,9))}
            if expected:
                assert method==expected,(method,expected,source)
            if flags:
                assert method=="native"
            seen[method]=seen.get(method,0)+1
            exact+=1

        for i in range(1,13):
            text=(HERE/"examples"/f"i{i}.py").read_text(encoding="ascii")
            for raw in (b"",b"\0",bytes(range(256)),bytes(range(256))+b"\xff",
                        b"\r\n"*8192, rng.randbytes(16383),rng.randbytes(24001)):
                seed=rng.randrange(1,100_000_000)
                for mode in ("auto","forced"):
                    invoke(text,raw,seed,mode)
        for i in range(cases):
            text=generated(rng)
            raw=rng.randbytes(rng.randrange(16384,35000))
            seed=rng.randrange(1,100_000_000)
            for mode in ("auto","forced"):
                invoke(text,raw,seed,mode)

        full=b"\xff"*16384
        # A four-state controller with two independent accumulators.
        rule=function("a = 0\nb = 0\np = 0",
             "if p == 0:\n    a += x\nelse:\n    b -= x\np = (p + 1) % 4","a, b, p")
        invoke(rule,full,1,"auto","table-4")
        # Last item needed after an abstract equality-only state.
        lag=function("s = 1\np = 9","if p == 7:\n    s += 1\np = x","s, p")
        invoke(lag,b"\x07"*16384+b"\xff",2,"auto","table-2")
        # Probe failures and conservative overflow bounds must go to
        # ordinary execution. An absent byte cannot cause a real error.
        for src,raw in (
            (function("s = 0","s += 64 // x","s"),full),
            (function("s = seed","s += x","s"),b"\0"*16384),
            (function("s = -1","if x == 0:\n    s -= -9223372036854775808","s"),b"\0"+full),
            (function("s = 0","s += x\ns -= x","s"),full),
            (function("s = 0\np = 0","s += p\np = x","s, p"),full),
            (function("s = 0\np = 0","s += 1\np = (p + 1) % 9","s, p"),full),
        ):
            invoke(src,raw,HI,"auto","native")
        for src,seed,raw in (
            (function("s = seed","s += x","s"),HI,full),
            (function("s = seed","s -= x","s"),LO,full),
            (function("s = seed","s += x\ns -= x","s"),HI,full),
            (function("s = 0","s += 7 // x","s"),0,full+b"\0"),
            (function("s = 0","x += 1","s"),0,full),
            (function("s = data","s += x","s"),0,full),
            (function("s = 0","s += data","s"),0,full),
            (function("s = 0","s += x","data"),0,full),
            (function("s = 0","if x == 1:\n    a = x\ns += a","s"),0,full),
            (function("s = 0","return 1","s"),0,full),
            (function("s = 0","s += 1","s")+"\x0cdef solve(data, seed):\n    return 9\n",0,full),
        ):
            for mode in ("auto","forced"):
                invoke(src,raw,seed,mode,bad=True)
    print("CPython matches",exact,"correct refusals",refused,seen)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("executable",type=Path)
    cli.add_argument("--cases",type=int,default=180)
    a=cli.parse_args()
    check(a.executable.resolve(),a.cases)
