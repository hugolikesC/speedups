"""Challenge early returns using source ranges, older cases and giant controls."""
import ast
from collections import Counter
from functools import partial
from hashlib import sha256
from itertools import product
from math import comb, isqrt, prod
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from sample import (Accelerator, BASE, GROUPS, HUGE, NAMES, ROOT, SEEDS, SIZES,
                    early, example, route)
from check_series import capture
from speedups.loops import _short


def axes(folder):
    """Independently read the actual ranges from each workload's source."""
    module = ast.parse((folder / "workload.py").read_bytes())
    fn, = [f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "total"]
    names = [x.arg for x in fn.args.posonlyargs + fn.args.args]
    nodes = sorted((n for n in ast.walk(fn) if isinstance(n, ast.Call) and
                    isinstance(n.func, ast.Name) and n.func.id == "range"),
                   key=lambda n: (n.lineno, n.col_offset))

    def value(n, env):
        if isinstance(n, ast.Name):
            return env[n.id]
        if isinstance(n, ast.Constant):
            assert type(n.value) is int
            return n.value
        if isinstance(n, ast.UnaryOp):
            assert isinstance(n.op, ast.USub)
            return -value(n.operand, env)
        assert isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub))
        left, right = value(n.left, env), value(n.right, env)
        return left + right if isinstance(n.op, ast.Add) else left - right

    def sizes(args):
        env = dict(zip(names, args, strict=True))
        return [len(range(*(value(x, env) for x in n.args))) for n in nodes]

    def prefix_total(f, args):
        # Only the fixed endpoint suite uses this check. Its charges have
        # degree <= 3 in each position, so a prefix sum has degree <= 4
        # in each axis length. Interpolate on a 5-point grid. Each call
        # below visits at most 16 cells, even for trillion-position tests.
        env = dict(zip(names, args, strict=True))
        fields = []
        for n in nodes:
            stop = n.args[1]
            assert isinstance(stop, ast.Name)
            assert sum(isinstance(x, ast.Name) and x.id == stop.id for x in ast.walk(fn)) == 1
            axis = range(*(value(x, env) for x in n.args))
            fields.append((names.index(stop.id), axis))
        assert len({i for i, _ in fields}) == len(fields) in (1, 2)
        assert all(len(axis) >= 5 for _, axis in fields)
        total = 0
        for corner in product(range(5), repeat=len(fields)):
            params = list(args)
            weight = 1
            for (index, axis), i in zip(fields, corner):
                params[index] = axis.start + i*axis.step
                k = len(axis)
                weight *= (-1)**(4-i) * comb(k, i) * comb(k-i-1, 4-i)
            assert sizes(params) == list(corner)
            total += weight * f(*params)
        return total

    return sizes, prefix_total


def coverage():
    counts = Counter()
    engine = Accelerator(verify=True)
    total = huge = 0
    for group in GROUPS:
        for i, key in enumerate(NAMES):
            folder, app, _ = example(group, key, i, 0)
            f = app["total"]
            count, prefix_total = axes(folder)
            for seed in (0, 1, *SEEDS):
                for n in (0, 1, *SIZES, 2000, HUGE):
                    extra = () if group == "span" else (group == "far",)
                    args = app["generate"](seed+i, n, *extra)
                    lengths = count(args)
                    rows = isqrt(n)
                    cols = (n + rows - 1) // rows if rows else 0
                    assert sorted(lengths) == ([n] if i < 16 else sorted([rows, cols])), (group, key, n, lengths)
                    expected = max(lengths[0], prod(lengths)) <= 384
                    direct = early.tiny(f, args)
                    selected = route(f, args, {})
                    if early._ENABLED:
                        assert direct == expected, (group, key, n, args, direct, lengths)
                    assert not direct or selected == "original", (key, args)
                    assert (selected == "original") == expected, (group, key, n)
                    counts[group, n, _short(f, args, {}), direct] += 1
                    if n == HUGE:
                        assert not direct and selected != "original"
                        huge += 1
                    if group != "span" and n in (2000, 200000, HUGE):
                        want = prefix_total(f, args)
                        if n != HUGE:
                            assert want == app["check"](*args)
                    else:
                        want = app["check"](*args)
                    assert type(want) is int and want == early.attempt(engine, f, *args)
                    total += 1
    assert total == 2304 and huge == 288
    print("Independent shape checks", total, "including", huge, "giants")
    print("Old short test / trial by group at eight", {
        g: [sum(v for (group, n, old, new), v in counts.items()
                if group == g and n == 8 and flag(old, new))
            for flag in (lambda a, b: a, lambda a, b: b)] for g in GROUPS})


def previous():
    engine = Accelerator(verify=True)
    cases = Counter()
    giant = 0
    for group in ("power-sums/cases", "small-calls/cases", "combinations/cases",
                  "combinations/review", "routes/cases", "expressions/cases", "remainders/cases"):
        for key in NAMES:
            path = BASE / group / key / "cases.py"
            for fn, args, kw in runpy.run_path(str(path))["cases"]():
                method = route(fn, args, kw)
                small = not kw and early.tiny(fn, args)
                assert not small or method == "original", (key, fn.__name__, args)
                want = capture(fn, args, kw)
                assert capture(partial(early.attempt, engine, fn), args, kw) == want
                cases[small, method == "original"] += 1
    assert sum(cases.values()) == 4732 and cases[True, False] == 0
    assert sum(v for (_, original), v in cases.items() if original) == 3961
    for i, key in enumerate(NAMES):
        w = BASE / "small-calls" / "witnesses" / key / "witnesses.py"
        for f, args, kw, want in runpy.run_path(str(w))["witnesses"]():
            assert kw or not early.tiny(f, args)
            assert route(f, args, kw) != "original"
            assert early.attempt(engine, f, *args, **kw) == want
            giant += 1
        folder = BASE / "power-sums" / "applications" / key
        app = runpy.run_path(str(folder / "workload.py"))
        reference = runpy.run_path(str(folder / "specialist.py"))["total"]
        for seed in (0, 1, 313314, 8331950, 11501739):
            for n in (HUGE, 10**13):
                args = app["generate"](seed+i, n)
                f = app["total"]
                assert not early.tiny(f, args)
                assert route(f, args, {}) == "powers"
                assert early.attempt(engine, f, *args) == reference(*args)
                giant += 1
    assert giant == 418
    print("Prior cases", sum(cases.values()), "immediate returns", cases[True, True],
          "giant witnesses", giant)


def up(x, n, s):
    total = 0
    for i in range(x, n + x, s):
        total += i
    return total


def down(x, n, s):
    return sum(i for i in range(x, x - n, s))


def endpoints(x, y, s):
    return sum(i for i in range(x, y, s))


def grid(x, n, s, y, m, t):
    total = 0
    for i in range(x, x + n, s):
        for j in range(y, m + y, t):
            total += i + j
    return total


def reverse_grid(x, n, s, y, m, t):
    return sum(i + j for i in range(x, n + x, s) for j in range(y, y - m, t))


def shadow(x, n, s, m):
    total = 0
    for x in range(x, x+n, s):
        for j in range(x, x+m, 1):
            total += x+j
    return total


def changed(x, n, s):
    n = n + 500
    total = 0
    for i in range(x, x+n, s):
        total += i
    return total


def default_step(x, n, s=2):
    return sum(i for i in range(x, x+n, s))


def challenge():
    engine = Accelerator(verify=True)
    count = 0

    def check(f, args, expected):
        nonlocal count
        if early._ENABLED:
            assert early.tiny(f, args) == expected, (f.__name__, args, expected)
        assert not expected or route(f, args, {}) == "original"
        assert capture(partial(early.attempt, engine, f), args, {}) == capture(f, args, {})
        count += 1

    for x in (-10**10, 0, 10**10):
        for span in (-1153, -769, -385, -384, -1, 0, 1, 383, 384, 385, 769, 1153):
            for s in (-5, -3, -1, 0, 1, 2, 3):
                expect = s != 0 and len(range(x, x+span, s)) <= 384
                check(up, (x, span, s), expect)
                check(down, (x, -span, s), expect)
                check(endpoints, (x, x+span, s), expect)
    for n in (0, 1, 2, 19, 20, 384, 385):
        for m in (0, 1, 2, 19, 20, 384, 385):
            expect = max(n, n*m) <= 384
            check(grid, (10**10, n*2, 2, -10**10, -m*3, -3), expect)
            check(reverse_grid, (10**10, n*2, 2, -10**10, m*3, -3), expect)
    check(grid, (0, 385, 1, 2, 0, 1), False)
    check(grid, (0, 2, 1, 2, 0, 0), False)
    check(grid, (0, 0, 1, 2, 0, 0), False)
    check(shadow, (10**10, 3, 1, 2), False)
    check(changed, (10**10, 8, 1), False)
    check(default_step, (10**10, 8), False)
    check(up, (10**10, True, 1), False)
    check(up, (10**15+1, 1, 1), False)
    assert early.attempt(engine, default_step, 10**10, 7, s=3) == default_step(10**10, 7, s=3)

    calls = []
    def effect(x, n):
        calls.append(x)
        raise LookupError(n)
    try:
        early.attempt(engine, effect, 4, 1)
    except LookupError as error:
        assert error.args == (1,)
    else:
        raise AssertionError("lost exception")
    assert calls == [4]
    print("Signed bounds and rejection cases", count, "plus keywords and an effectful exception")


def checks():
    for line in (HERE / "frozen.sha256").read_text(encoding="ascii").splitlines():
        digest, path = line.split()
        assert sha256((ROOT / path).read_bytes()).hexdigest() == digest, path
    challenge()
    previous()
    coverage()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    checks()
