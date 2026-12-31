"""Check the register total by literal enumeration and a parity argument."""

import ast
from math import comb
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from workload import SOURCE, direct, generate, specialist


def check_source():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    query = ast.parse(SOURCE, mode="eval").body
    module = ast.parse((here / "workload.py").read_text(encoding="ascii"))
    function, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(query) == ast.dump(function.body[-1].value)
    assert isinstance(query, ast.Call) and query.func.id == "sum"
    generator, = query.args
    assert isinstance(generator, ast.GeneratorExp)
    clauses = generator.generators
    assert [c.target.id for c in clauses] == ["drinks", "specials", "pastries"]
    assert all(c.iter.func.id == "range" and len(c.iter.args) == 1 and not c.ifs
               for c in clauses)
    assert clauses[0].iter.args[0].id == "n"
    names = {node.id for node in ast.walk(query) if isinstance(node, ast.Name)}
    return names - {"range", "sum"} - {clause.target.id for clause in clauses}


def by_parity(params):
    # Write pastries = 2b + e, where e is zero or one. Then specials
    # equal b+c+e with c nonnegative. With a regular drinks and d unused
    # places below redemption, a+b+c+d = n-1-e. This is a bijection.
    total = 0
    for e in (0, 1):
        places = params["n"] - 1 - e
        if places < 0:
            continue
        cards = comb(places + 3, 3)
        # Mark one unit of a coordinate. Splitting there leaves five
        # nonnegative parts totalling places-1, counting that coordinate.
        units = comb(places + 3, 4)
        total += params["regular"] * units
        total += params["premium"] * (units + units + e * cards)
        total += params["bakery"] * (2 * units + e * cards)
    return total


def main():
    names = check_source()
    assert names == {"n", "regular", "premium", "bakery"}
    prices = set()
    for seed in range(64):
        for n in range(10):
            params = generate(seed, n)
            assert type(params) is dict and set(params) == names
            assert params == generate(seed, n) and params["n"] == n
            assert all(type(v) is int for v in params.values())
            assert 0 < params["bakery"] < params["regular"] < params["premium"] <= 1000000
            prices.add((params["regular"], params["premium"], params["bakery"]))
            before = params.copy()
            literal = direct(params)
            fast = specialist(params)
            assert type(literal) is int and type(fast) is int
            assert literal == fast == by_parity(params), (params, literal, fast)
            assert params == before
        for n in (10**12 - 1, 10**12):
            params = generate(seed, n)
            assert params["n"] == n
            result = specialist(params)
            assert type(result) is int and result == by_parity(params), params
    assert len(prices) == 64
    # Empty card, one regular drink, or one specialty with 0, 1 or 2 pastries.
    assert direct(generate(0, 2)) == 0 + 5 + 7 + 8 + 9


if __name__ == "__main__":
    main()
