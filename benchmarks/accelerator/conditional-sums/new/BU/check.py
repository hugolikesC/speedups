"""Check the tariff's syntax and compare it with an itemised invoice."""

import ast
import builtins
import keyword
import sys
from math import isqrt
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import workload
finally:
    sys.path.pop(0)


def shape(node):
    """Count expression nodes, depth and degree, excluding the tests."""
    if isinstance(node, ast.Name):
        assert node.id not in ("n", "sum", "range")
        return 1, 1, int(node.id == "x")
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return 1, 1, 0
    if isinstance(node, ast.IfExp):
        left, right = node.body, node.orelse
    else:
        assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        left, right = node.left, node.right
    a, b, c = shape(left)
    d, e, f = shape(right)
    product = isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult)
    return 1 + a + d, 1 + max(b, e), c + f if product else max(c, f)


def syntax():
    source = workload.SOURCE
    assert source.isascii() and len(source) <= 1024 and source.splitlines() == [source]
    call = ast.parse(source, mode="eval").body
    module = ast.parse(Path(workload.__file__).read_text(encoding="utf-8"))
    direct, = (s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct")
    returned, = (s.value for s in ast.walk(direct) if isinstance(s, ast.Return))
    assert ast.dump(returned) == ast.dump(call)

    assert call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    loop, = gen.generators
    assert loop.target.id == "x" and ast.unparse(loop.iter) == "range(n)"
    assert not loop.ifs and not loop.is_async
    nodes, depth, degree = shape(gen.elt)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    tests = [ast.unparse(t.test).replace(" ", "") for t in ast.walk(gen.elt)
             if isinstance(t, ast.IfExp)]
    assert len(tests) == 5
    assert set(tests) == {
        f"{k}a*x*x+{k}b*x+{k}c{op}0"
        for k, op in zip("hpdsk", ("<=", ">=", "<", ">", "=="))
    }
    names = {t.id for t in ast.walk(call) if isinstance(t, ast.Name)} - {"x", "range", "sum"}
    assert "n" in names and len(names) <= 64
    for name in names:
        assert name[0].isalpha() and name.isidentifier()
        assert not keyword.iskeyword(name) and not hasattr(builtins, name)
    return names


def window(params, tag):
    """Recover the billed half-open interval from its integer roots."""
    a, b, c = (params[tag + suffix] for suffix in "abc")
    assert a in (-1, 1)
    disc = b*b - 4*a*c
    root = isqrt(disc)
    assert root*root == disc
    assert (-b - root) % (2*a) == (-b + root) % (2*a) == 0
    first, last = sorted(((-b - root) // (2*a), (-b + root) // (2*a)))
    assert 0 <= first <= last <= max(0, params["n"] - 1)
    return first, min(last + 1, params["n"])


def invoice(p):
    """Bill baseline and extra courts separately using counts of slots."""
    n, step, cap = p["n"], p["step"], p["ceiling"]
    heats = window(p, "h")
    peak_start, peak_stop = window(p, "p")
    on, off = window(p, "s")
    assert (p["da"], p["db"], p["dc"]) == (0, step, -cap)
    assert window(p, "k") == (0, n)
    capped_at = (cap + step - 1) // step

    def per_court(start, stop):
        length = stop - start
        premium = max(0, min(stop, peak_stop) - max(start, peak_start))
        subtotal = p["base"] * length + (p["peak"] - p["base"]) * premium
        # An arithmetic series until the discount reaches the cap.
        early = max(0, min(stop, capped_at) - start)
        saving = step * early * (2*start + early - 1) // 2
        return subtotal - saving - cap * (length - early)

    courts = p["courts"] * per_court(0, n) + p["extra"] * per_court(*heats)
    return courts + p["attendant"] * (n - (off - on)) + p["key_fee"] * min(n, 2)


def check():
    names = syntax()
    coefficients = {tag + suffix for tag in "hpdsk" for suffix in "abc"}
    for seed in (0, 1, 7, -7, 32, -91, 610, 10**25):
        for n in (*range(41), 10**15):
            p = workload.generate(seed, n)
            assert type(p) is dict and p.keys() == names and p["n"] == n
            assert p == workload.generate(seed, n)
            for key, value in p.items():
                assert type(key) is str and type(value) is int
                if key != "n":
                    assert abs(value) <= (10**30 if key in coefficients else 10**6)
            expected = invoice(p)
            if n <= 40:
                assert workload.direct(p) == expected, (seed, n)
                if n == 1:
                    assert expected == (p["courts"] + p["extra"]) * p["peak"] + p["key_fee"]
            else:
                for tag in "hps":
                    a, b = window(p, tag)
                    assert 0 < a < b < n
                assert 0 < p["step"] < p["ceiling"] < p["base"] < p["peak"]
                assert expected > 0


if __name__ == "__main__":
    check()
    print("ok")
