"""Compare a built command against CPython and independently evaluate each result."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
from subprocess import run, PIPE
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
LO, HI = -(1 << 63), (1 << 63)-1


def execute(exe, path, args, report=False):
    return run([str(exe), *(["--report"] if report else []), str(path), "solve", *map(str, args)],
               stdout=PIPE, stderr=PIPE, timeout=20)


def compare(exe, path, program, args, n, report=True):
    data = program.encode("ascii")
    path.write_bytes(data)
    ns = {"__name__": "isolated", "__file__": str(path)}
    exec(compile(data, str(path), "exec"), ns)
    answer = ns["solve"](*args)
    child = execute(exe, path, args, report)
    if child.returncode or child.stderr:
        raise AssertionError((program, args, child.returncode, child.stderr))
    out = child.stdout
    if report:
        stamp, sep, out = out.partition(b"\n")
        counts = list(map(int, stamp.split()))
        assert sep and len(counts)==5 and min(counts)>=0 and sum(counts[:4])==n and counts[4]<=32
    assert out == (repr(answer)+"\n").encode("ascii"), (out,answer,program,args)
    return 1


def test(exe, count):
    matched = 0
    refused = 0
    with TemporaryDirectory() as tmp:
        p = Path(tmp)/"test.py"
        for k in range(1,13):
            program = (HERE.parent/"applications"/f"g{k}.py").read_text(encoding="ascii")
            for i, n in enumerate((0,1,8,49,196,50_021)):
                matched += compare(exe,p,program,(716291+k,n),n,i!=2)
        ranged = """def solve(a,b,d):
    k = -83
    v = 0
    for k in range(a,b,d):
        v = k
    return v, k
"""
        for args in ((0,10,2),(LO,HI,HI),(HI,LO,LO),(HI,LO,LO//55),(LO,HI,HI//500),
                     (9,0,1), (11,20,-7),(LO+3,LO,-5),(HI-3,HI,5),(0,0,-1)):
            matched += compare(exe,p,ranged,args,len(range(*args)))
        examples = [
            ("s = 0", "s += i * i", "s"),
            ("x = 7", "x = x + 1", "x,"),
            ("v = -17", "v += n + a\n        n -= 1", "(n, v)"),
            ("x = a", "if i == 41:\n            a = 1\n        x += a", "x, a"),
            ("x = a", "if i == 41:\n            a += 1\n        x += a", "a, x"),
            ("s = 13", "if i < 4 or 13 // (i-3) < 2:\n            s -= 1", "s"),
            ("x = a", "x -= -a", "((x))"),
            ("_store0 = n", "_store0 -= 1\n        y = i+_store0", "y, _store0"),
            ("x = 0", "if i < a:\n            y = 9\n        else:\n            y = i", "y"),
            ("x = 1", "x += i\n        y = x * 2", "(x, (y+3),)"),
            ("s = 0", "s += a % -1", "s"),
        ]
        for n in (1,49,53,299,5_003):
            for before, body, end in examples:
                program = ("def solve(a, n):\n    "+before+"\n    for i in range(n):\n        "
                           +body+"\n    return "+end+"\n")
                matched += compare(exe,p,program,(-17,n),n)
        simple = "def solve(n):\n    for i in range(n):\n        y = i + 1\n    return y\n"
        comment = '\ndef control(n):\n    """A separate implementation."""\n    return n\n'
        matched += compare(exe,p,simple+comment,(81,),81)
        matched += compare(exe,p,simple.replace("\n","\r\n"),(77,),77)
        rng = Random(78110951)
        for _ in range(count):
            a, b, n = rng.randrange(-50,51), rng.randrange(-331,332), rng.randrange(1,1_200)
            delta = rng.choice((-7,1,2,4,31,42))
            threshold = rng.randrange(0, n+2)
            divisor = rng.choice((-13,-5,-3,2,5,9))
            program = f"""def solve(a, b, n):
    total = 0
    x = a
    for i in range(n):
        if i == {threshold}:
            a += b
        if (i + x) % {divisor} == 0 or (x < b and i >= {delta}):
            x += {delta}
        else:
            x = (x + a) % 413
        total += (x - b) // {divisor} if x else -i
    extra = x + a
    return x, total, extra
"""
            matched += compare(exe,p,program,(a,b,n),n)
        bad = [
            (simple,(0,)), (simple,(100_000_001,)), (simple,(HI+1,)), (simple,(LO-1,)),
            (simple,()), (simple,(8,9)), ("", (2,)), ("a"*131073,(2,)),
            ("# coding: unicode_escape\n"+simple,(2,)), ("@decorate\n"+simple,(2,)),
            (simple+simple,(2,)), (simple+"def range(n):\n    return n\n",(2,)),
            (simple+"def h(x=(solve:=1)):\n    return x\n",(2,)),
            (simple.replace("in range(n)", "in range(2,5,0)"),(3,)),
            (simple.replace("i + 1","abs(n)"),(2,)),
            (simple.replace("i + 1","n * n").replace("range(n)","range(1)"),(HI,)),
            (simple.replace("i + 1",f"{LO} // -1"),(1,)),
            (simple.replace("i + 1",f"{HI} + (i // 5000)"),(5_001,)),
            (simple.replace("i + 1","1 // (i - 511)"),(512,)),
            (simple.replace("y = i + 1","if i > 0:\n            y = 3"),(4,)),
            (simple.replace("y = i + 1","i += 1\n        y = i"),(2,)),
            (simple.replace("y = i + 1","return i"),(2,)),
            (simple.replace("y = i + 1","y = i\n        break"),(2,)),
            (simple.replace("i + 1","unknown"),(2,)),
            (simple.replace("i + 1","True"),(2,)),
        ]
        for src,args in bad:
            p.write_bytes(src.encode("ascii"))
            child=execute(exe,p,args)
            assert child.returncode==1 and not child.stdout and child.stderr.startswith(b"looprun: "), (
                args,child.returncode,child.stdout,child.stderr)
            refused+=1
    print("Exact CPython matches", matched, "correct refusals", refused)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("command", type=Path)
    parser.add_argument("--cases", type=int, default=192)
    opt=parser.parse_args()
    test(opt.command.resolve(),opt.cases)
