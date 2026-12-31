"""Verify the literal ledger against independent period totals."""

import ast
import builtins
import keyword
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_source():
    assert type(NAMES) is tuple and 3 <= len(NAMES) == len(set(NAMES)) <= 8
    for name in NAMES:
        assert name.isascii() and name[0].isalpha() and name.isidentifier()
        assert not (keyword.iskeyword(name) or keyword.issoftkeyword(name))
        assert not hasattr(builtins, name)
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert 1 <= len(SOURCE.splitlines()) <= 12
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    fn, = (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "direct")
    unpack, loop, result = fn.body
    assert isinstance(unpack, ast.Assign) and unpack.value.id == "state"
    assert tuple(item.id for item in unpack.targets[0].elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(ast.parse(SOURCE))
    assert isinstance(result, ast.Return)
    assert tuple(item.id for item in result.value.elts) == NAMES


def forecast(state, days):
    stock, first, second, demand, growth, requested, accumulated = state
    even = days // 2
    odd = days - even
    arrivals = 12 * (odd * first + even * second)
    orders = demand * days + growth * comb(days, 2)
    # Each receipt affects all closes from its arrival through the last day.
    # Odd-day deliveries have weights days, days-2, ... and even-day
    # deliveries have weights days-1, days-3, ...
    incoming_days = 12 * odd * ((even + 1) * first + even * second)
    order_days = demand * comb(days + 1, 2) + growth * comb(days + 1, 3)
    closing_sum = accumulated + stock * days + incoming_days - order_days
    if odd != even:
        first, second = second, first
    return (stock + arrivals - orders, first, second, demand + growth * days,
            growth, requested + orders, closing_sum)


def check_examples():
    assert direct((14, 1, 0, 10, 2, 0, 0), 4) == (-14, 1, 0, 18, 2, 52, 8)
    for seed in range(-15, 17):
        state = generate(seed)
        assert state == generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(x) is int and abs(x) <= 1000000 for x in state)
        for days in (0, 1, 2, 3, 4, 7, 15, 28, 31, 90):
            actual = direct(state, days)
            assert type(actual) is tuple and all(type(x) is int for x in actual)
            assert actual == forecast(state, days), (seed, days, actual)
        # Continue an existing report without clearing its two totals.
        assert direct(direct(state, 13), 18) == forecast(state, 31)


def check_bounds():
    d = len(NAMES)
    zero = (0,) * d
    units = [tuple(int(i == j) for i in range(d)) for j in range(d)]
    for days in (1, 2, 10**15 - 1, 10**15):
        assert forecast(zero, days) == zero
        for unit in units:
            column = forecast(unit, days)
            if days == 1:
                assert column == direct(unit, 1)
                assert max(map(abs, column)) <= 12
            assert max(abs(x).bit_length() for x in column) <= 154
            first = days // 3
            assert forecast(forecast(unit, first), days - first) == column


if __name__ == "__main__":
    check_source()
    check_examples()
    check_bounds()
    print("Verified source, 320 small comparisons and analytic coefficient bounds")
