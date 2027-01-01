"""Compare first results against CPython, including range, branch and binding edges."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
LO, HI = -(1 << 63), (1 << 63) - 1
SQUARE = """def f(start, stop, stride):
    count = 0
    for j in range(start, stop, stride):
        count += j * j
    return count
"""
WIDE = """def f(start, stop, stride):
    x = 0
    for i in range(start, stop, stride):
        x = i
    return x, i
"""
SWAP = """def f(a, b, n):
    i = 27
    s = 0
    for i in range(n):
        a, b = b, a
        if -3 < a < 17 and (a != 0 or b):
            s += +a if a else b
        elif not b:
            s -= 3
        else:
            s += a % -3
    s += 2
    return a, b, s, i
"""
REUSE = """def f(n):
    a = 0
    for i in range(n):
        n -= 2
        a = a + 1 if i < n else a - 2
    return a, n
"""
BOUND = """def f(n):
    x = 1
    for i in range(n):
        x += i
    return x
"""


def failed(api, program, args):
    try:
        api.run(program, "f", *args)
    except (ValueError, TypeError, ZeroDivisionError, OverflowError):
        return
    raise AssertionError((program, args))


def compare(api, program, *args):
    ns = {}
    exec(compile(program, "<trusted>", "exec"), ns)
    expected = ns["f"](*args)
    actual = api.run(program, "f", *args)
    assert type(actual) is type(expected) and actual == expected, (args, actual, expected, program)
    return 1


def check(api, amount):
    checked = 0
    for a, b, stride in ((0,0,1), (231,-10,-2), (1,29,7), (1000,-452,-17),
                         (4,0,1), (-913,174,9), (17,241,-3)):
        checked += compare(api, SQUARE, a, b, stride)
    for args in ((LO,HI,HI),(HI,LO,LO),(LO,HI,HI//49),(HI,LO,LO//1024)):
        checked += compare(api, WIDE, *args)
    for n in (-1,0,1,3,4,5,6,48,49,128,2191):
        for a, b in ((0,-3),(-4,0),(9,18),(17,17)):
            checked += compare(api, SWAP, a, b, n)
        checked += compare(api, REUSE, n)
        checked += compare(api, BOUND.encode(), n)
    assert api.report(SQUARE, "f", 0, 1_000_000, 1)["polynomial"] > 999_980
    bad = [
        b"# coding: unicode_escape\n"+BOUND.replace("x = 1",r"x = 1 # \n    x = 7").encode(),
        b"# note\r\n# coding: latin1\r\n"+BOUND.encode(),
        BOUND.replace("x = 1", "x = 1\n    if 0:\n        for j in (yield 0)(1):\n            x += j"),
        BOUND + "def other(x=(f:=None)):\n    return x\n",
        BOUND + "def range(n):\n    return ()\n",
        BOUND + "def f(n):\n    return n\n",
        BOUND.replace("x = 1", "x = 1\n    if 0:\n        range = 2"),
        BOUND.replace("x = 1", "x = 1\n    if 0:\n        (range := 2)"),
        BOUND.replace("x += i", "x += abs(i)"),
        BOUND.replace("x += i", "x += i\n        i += 1"),
        BOUND.replace("x += i", "x += i\n        break"),
        BOUND.replace("x += i", "if i:\n            tmp = 3\n        x += tmp"),
        BOUND.replace("x += i", "x += 1 // (i - 2)"),
        BOUND.replace("x = 1", f"x = {HI}"),
        BOUND.replace("x += i", "x += 1 << i"),
        BOUND.replace("x += i", "x += i and x"),
        BOUND.replace("x += i", "x += (i < x)"),
        BOUND.replace("x += i", "x += missing"),
        BOUND.replace("x += i", "return 0"),
        BOUND.replace("x += i", "x += 1.0"),
        BOUND.replace("return x", "return 'wrong'"),
        "@unknown\n"+BOUND, "x=3\n"+BOUND, "", b"\0", b"\xff", "a"*131073,
    ]
    for s in bad:
        failed(api, s, (4,))
    for args in ((True,), (None,), (4.0,), (HI+1,), (LO-1,), (100_000_001,), (), (1,2)):
        failed(api, BOUND, args)
    failed(api, WIDE, (1, 1, 1))
    failed(api, SQUARE, (1, 2, 0))
    rng = Random(3759811)
    for _ in range(amount):
        a, b, c, d = [rng.randint(-29, 29) for _ in range(4)]
        m = rng.choice((-7, -5, -2, 2, 3, 17))
        n = rng.choice((0, 1, 6, 17, 49, 129, 331, 577, 3_111))
        src = f"""def f(seed, n):
    x, y = seed, {-d}
    total = 0
    for i in range(n):
        if (x + {a}) % {m} == 0 or (x < y and i >= {c}):
            x, y = y + {d}, (x + {a}) % 43
        else:
            x += {b}
            y -= {c}
        total += (x - y) // {m} if x else i
    return total, x, y
"""
        checked += compare(api, src, rng.randrange(-4000,4001), n)
    print("Matched", checked, "Python results and rejected", len(bad)+10, "invalid or unsupported requests.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--cases", type=int, default=256)
    arg = parser.parse_args()
    sys.path.insert(0, str(arg.directory.resolve()))
    import instant_loop
    check(instant_loop, arg.cases)
