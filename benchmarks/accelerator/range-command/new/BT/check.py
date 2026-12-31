"""Verify the expression and compare with a simulated archive writer."""

import ast
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    fn, = (item for item in tree.body if isinstance(item, ast.FunctionDef)
           and item.name == "direct")
    result, = (stmt for stmt in fn.body if isinstance(stmt, ast.Return))
    call = ast.parse(SOURCE, mode="eval").body
    assert ast.dump(call) == ast.dump(result.value)
    assert isinstance(call, ast.Call) and call.func.id == "sum"
    query, = call.args
    assert isinstance(query, ast.GeneratorExp)
    assert len(query.generators) == 3
    assert not any(g.ifs for g in query.generators)
    assert sum(1 for _ in ast.walk(query.elt)) <= 50
    bounds = [g.iter.args[0] for g in query.generators]
    assert bounds[0].id == "n"
    terms = {node.id for node in ast.walk(bounds[2]) if isinstance(node, ast.Name)}
    assert terms == {query.generators[0].target.id, query.generators[1].target.id}
    names = {node.id for node in ast.walk(query) if isinstance(node, ast.Name)}
    return names - {"range"} - {g.target.id for g in query.generators}


def archive(p):
    total = 0
    # One fixture for each pair of counts. Advance the clock after each write.
    for originals in range(1, p["n"] + 1):
        for rechecks in range(originals + 1):
            elapsed = originals * p["index_us"] + rechecks * p["link_us"]
            for _ in range(originals + rechecks):
                elapsed += p["write_us"]
                total += elapsed
    return total


def interpolate(p):
    # The linear charge summed over three affine bounds has degree at most
    # four. Use independent small simulations and Newton's forward formula.
    samples = [archive(dict(p, n=k)) for k in range(7)]
    answer = 0
    for order in range(5):
        answer += samples[0] * comb(p["n"], order)
        samples = [b - a for a, b in zip(samples, samples[1:])]
    assert samples == [0, 0]
    return answer


def check():
    required = check_source()
    # One original, with no recheck or one recheck, gives three writes
    # finishing at 2+5, 2+3+5 and 2+3+10 microseconds.
    sample = dict(n=1, index_us=2, link_us=3, write_us=5)
    assert archive(sample) == direct(sample) == specialist(sample) == 32
    for seed in range(-5, 19):
        for n in range(11):
            p = generate(seed, n)
            assert type(p) is dict and set(p) == required
            assert p == generate(seed, n) and p["n"] == n
            assert all(type(v) is int and 0 <= v <= 1000000 for v in p.values())
            loop = direct(p)
            shortcut = specialist(p)
            assert type(loop) is type(shortcut) is int
            assert loop == shortcut == archive(p)
    for n in (10**12 - 1, 10**12):
        for seed in (0, 11, 73):
            p = generate(seed, n)
            assert p["n"] == n and specialist(p) == interpolate(p)
        # Separately test each contribution so compensating errors cannot hide.
        for key in ("index_us", "link_us", "write_us"):
            p = dict(n=n, index_us=0, link_us=0, write_us=0)
            p[key] = 1
            assert specialist(p) == interpolate(p)


if __name__ == "__main__":
    check()
