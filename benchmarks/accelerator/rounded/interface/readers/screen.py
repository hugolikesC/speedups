"""Check a partial formula translator on ordinary bounded arithmetic syntax."""
from pathlib import Path
from random import Random
from collections import Counter
import runpy
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(ROOT), str(HERE.parents[1])]
from speedups._rounded_query import read
import model

NAMES = tuple(model.NAMES)


def readers():
    return {key: runpy.run_path(str(HERE / "solvers" / key / "reader.py"))["read"] for key in NAMES}


def examples(key, seed):
    generate = runpy.run_path(str(HERE / "workloads" / key / "examples.py"))["examples"]
    rows = generate(seed)
    assert rows == generate(seed) and len(rows) == 8, key
    for j, (label, source, params) in enumerate(rows):
        assert 8 <= params["n"] <= 256
        try:
            args = read(source, params)
        except (TypeError, ValueError):
            args = None
        assert (args is None) == (j >= 6), (key, label, args, j)
        yield label, source, params


def known():
    for j, key in enumerate(NAMES):
        app = model.load("forms", key)
        for seed in (0, 1, 29134+j):
            yield f"forms/{key}/{seed}", app.SOURCE, app.generate(seed, 321)
        for seed in (0, 1, 37341+j, 93807+j):
            for i, (_, text, params) in enumerate(examples(key, seed)):
                yield f"applications/{key}/{seed}/{i}", text, params
        samples = runpy.run_path(str(HERE/"samples"/key/"samples.py"))["samples"]()
        assert len(samples) == 10
        for i, (source, params) in enumerate(samples):
            yield f"samples/{key}/{i}", source, params
        items = runpy.run_path(str(HERE.parent/"edge"/key/"cases.py"))["cases"]()
        for i, (_, source, params, _) in enumerate(items):
            yield f"boundaries/{key}/{i}", source, params


def generated():
    rng = Random(960062)
    for i in range(2400):
        a = rng.choice((-10**15, -5000, -7, 0, 1, 21, 10**15))
        b = rng.choice((-100, -1, 0, 1, 50, 100))
        d = rng.choice((1, 2, 3, 7, 101, 10**15))
        params = dict(n=rng.randint(0, 200), a=a, b=b, d=d)
        y = rng.choice(("((a*x+b)//d)", "((b+x*a)//d)", "((-(-a*x)- -b)//(+d))"))
        x = rng.choice(("x", "(+x)", "(-x)", "(x+0)", "(x-1)", "(-1+x)"))
        another = rng.choice((y, "((2*b+2*a*x)//(2*d))", "((a*x+b+1)//d)"))
        op = rng.choice(("+", "-", "*"))
        term = rng.choice(("1", "2", "1000000", "1000001", "0", "-3", "00", "1_0", "0xa"))
        exponent = rng.choice(("0", "1", "2", "3", "4", "(2)", "+2"))
        body = (f"({x}{op}{y})**{exponent}", f"{term}*{y}*{x}",
                f"{term}*({y}-{another})", f"{y}{op}{another}*{x}", f"(-{y}**2+{x})*{term}",
                f"{y}*({x}+{term})+{another}", f"({x}*{y})**{exponent}",
                f"({y}//{term})**2")[i % 8]
        yield f"generated/{i}", "sum("+body+" for x in range(n))", params
    for depth in range(16, 29):
        body = "+"*depth + "(x//2)"
        yield f"depth/{depth}", "sum("+body+" for x in range(n))", {"n": 8}
    for count in range(46, 54):
        body = "x//2"
        level = ["x"]*(count*2)
        while len(level)>1:
            level = ["("+x+"+"+y+")" for x,y in zip(level[::2],level[1::2])] + (
                [level[-1]] if len(level)%2 else [])
        yield f"nodes/{count}", f"sum({body}+{level[0]} for x in range(n))", {"n": 8}


def valid_shape(result):
    if type(result) is not tuple or len(result) != 5:
        return False
    try:
        model.validate(*result)
    except (TypeError, AssertionError):
        return False
    return True


def check():
    choices = readers()
    failures, coverage = {}, Counter()
    count = valid = 0
    for label, text, params in (*known(), *generated()):
        if not (1 <= len(text) <= 1024 and text.isascii() and all(c.isalnum() or c in "_ ()+-*/" for c in text)):
            continue
        text = text.strip(" ")
        count += 1
        try:
            want = read(text, params)
        except (TypeError, ValueError):
            want = None
        if want is not None:
            valid += 1
        for key, function in choices.items():
            if key in failures:
                continue
            saved = params.copy()
            try:
                got = function(text, saved)
            except Exception as exc:
                failures[key] = (label, type(exc).__name__)
                continue
            if saved != params:
                failures[key] = (label, "modified parameters")
            elif got is not None and (not valid_shape(got) or got != want):
                failures[key] = (label, "wrong translation")
            elif got is not None:
                coverage[key] += 1
    return count, valid, failures, coverage


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    count, valid, failures, coverage = check()
    print(count, "examples", valid, "accepted", len(failures), "ineligible")
    print(failures)
    print(coverage.most_common())
