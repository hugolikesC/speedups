"""Compare the proposed public reader with its original on a mix of expressions."""
from collections import Counter
from itertools import chain
from pathlib import Path
from random import Random
import runpy
import sys
import warnings

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from screen import NAMES, read, known, generated, valid_shape
from speedups._round_fast import read as combined, _try_read


def targeted():
    for key in NAMES:
        fn = runpy.run_path(str(HERE.parent/"grammar"/key/"grammar.py"))["examples"]
        for i, (text, params) in enumerate(fn()):
            yield (key, i), text, params


def mix(seed=370107):
    # Generate bounded arithmetic with and without explicit grouping. Operation
    # limits and invalid syntax are deliberately left to the reference.
    rng = Random(seed)
    def term(level):
        if not level or not rng.randrange(4):
            return rng.choice(("x", "x", "1", "2", "0", "a", "3", "(x//7)", "(2*x//14)",
                               "(-x//7)", "((x-x)//2)", "0**0", "(-x)", "x**(1)", "-3"))
        exp = term(level-1)
        how = rng.randrange(8)
        if how == 0:
            return "("+exp+")"
        if how == 1:
            return rng.choice(("+", "-", "--", "+-"))+exp
        if how == 2:
            return exp+"**"+rng.choice(("0", "1", "(2)", "((3))", "4", "-1", "2**1"))
        return exp+rng.choice(("+", "-", "*", " * ", "//", "**", " + "))+term(level-1)

    for j in range(15000):
        value = term(rng.randint(1, 5))
        if j % 3:
            value += "+x//7"
        if j % 5 == 0:
            at = rng.randint(0, len(value))
            value = value[:at]+rng.choice((" ", "/", "*", "(", ")", "9", "0", "-", "_", "+"))+value[at:]
        text = "sum("+value+" for x in range(n))"
        params = dict(n=rng.choice((0, 1, 17, 10**15)))
        if "a" in value:
            params["a"] = rng.choice((0, 17, 10**15, -10**15))
        yield j, text, params
    for k in range(220):
        for j, value in enumerate((
                "("*k+"x//7"+")"*k, "-"*k+"x//7", "x//7"+"+1"*k,
                "(x//7)**"+"("*k+"2"+")"*k, "x//7+"+"0"*k+"1")):
            yield (k, j), "sum("+value+" for x in range(n))", dict(n=7)


def outcome(fn, text, params):
    try:
        result = fn(text, params)
    except (ValueError, TypeError) as exc:
        return type(exc)
    assert valid_shape(result)
    return result


def check():
    if not __debug__:
        raise RuntimeError("enable assertions")
    counts = Counter()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        warnings.simplefilter("ignore", DeprecationWarning)
        for label, text, params in chain(known(), generated(), targeted(), mix()):
            saved = params.copy()
            want = outcome(read, text, params)
            got = outcome(combined, text, params)
            assert got == want and params == saved, (label, text, params, want, got)
            if isinstance(got, tuple):
                passed = _try_read(text.strip(" "), params) is not None
                counts["direct" if passed else "fallback"] += 1
            else:
                counts["rejected"] += 1
    return counts


if __name__ == "__main__":
    counts = check()
    print(sys.version.split()[0], sum(counts.values()), dict(counts))
