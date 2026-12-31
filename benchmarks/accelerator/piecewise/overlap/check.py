"""Cross-check rate products with exact integer reference methods."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import model
from product import eligible, total
from speedups.piecewise import _solve, _validate


def read(path):
    spec = spec_from_file_location("overlap_" + path.parent.name, path)
    m = module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def route(n, expr):
    return total(n, expr) if eligible(expr) else _solve(n, expr)


def public(n, expr):
    _validate(n, expr)
    return route(n, expr)


def boundaries():
    pairs = set()
    for team in model.NAMES:
        entries = read(HERE / "edges" / team / "stress.py").cases()
        assert len(entries) == len({row[0] for row in entries}) == 3
        for key, n, e, answer in entries:
            model.validate(n, e)
            assert 10**9 <= n <= 10**15 and eligible(e) and (n, e) not in pairs
            assert type(answer) is int and answer == model.oracle(n, e) == _solve(n, e) == public(n, e)
            pairs.add((n, e))
            yield team + "/" + key, n, e, answer
    assert len(pairs) == 72


def random_cases():
    rng = Random(61098)
    for i in range(14400):
        n = rng.randrange(65) if i < 10800 else rng.randrange(10**9, 10**15 + 1)
        def rate(op):
            start, end = rng.randrange(-5, n + 5), rng.randrange(-5, n + 5)
            if n > 10**8:
                start, end = min(n - 1, start), min(n - 1, end)
            kind = rng.randrange(6)
            if kind == 0:
                a, b, c = 0, rng.randrange(-8, 9), rng.choice((-1, 1)) * start
            elif kind == 1:
                a = b = 0
                c = rng.randrange(-1, 2)
            elif kind == 2:
                a, b, c = (rng.randint(-10**30, 10**30) for _ in range(3))
            else:
                a = rng.choice((-1, 1))
                b, c = -a * (start + end), a * start * end
                if kind == 4:
                    c += rng.randint(-2, 2)
                elif kind == 5:
                    b += rng.choice((-1, 1))
            return ("if", op, a, b, c, rng.randint(-10**6, 10**6), rng.randint(-10**6, 10**6))
        left = rate(model.OPS[i % 6])
        right = rate(model.OPS[(i // 6) % 6])
        yield n, ("*", left, right)


def check():
    for index, (n, e) in enumerate(random_cases()):
        model.validate(n, e)
        answer = model.oracle(n, e)
        assert answer == _solve(n, e) == public(n, e) == total(n, ("*", e[2], e[1])), index
        if n <= 64:
            assert answer == sum(model.value(e, x) for x in range(n)), index
    assert index + 1 == 14400
    assert len(list(boundaries())) == 72
    print("Verified 14,400 synthetic problems and 72 large boundary cases")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    check()
