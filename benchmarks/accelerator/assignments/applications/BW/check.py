"""Validate the literal step and check it against a stock conservation law."""

import ast
import builtins
import keyword
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import workload


def check_body():
    names = workload.NAMES
    assert type(names) is tuple and 3 <= len(names) == len(set(names)) <= 8
    for name in names:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    source = workload.SOURCE
    assert source.isascii() and len(source) <= 1024
    assert set(source) <= set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_ (),+-*=\n")
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12 and all(line and line == line.strip() for line in lines)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (item for item in module.body
                 if isinstance(item, ast.FunctionDef) and item.name == "direct")
    unpack, loop, result = function.body
    assert tuple(v.id for v in unpack.targets[0].elts) == names
    assert tuple(v.id for v in result.value.elts) == names
    assert isinstance(loop, ast.For)
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    body = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(body) == ast.dump(ast.parse(source))


def ledger(state, ticks):
    stock, first, second, lots, growth, cards, waste = state
    # The last two orders are the only replacements still outstanding.
    def outstanding(day):
        if day == -2:
            return first
        if day == -1:
            return second
        batches = lots + day * growth
        return 500 * batches // 4 + 3 * batches + 6

    a = outstanding(ticks - 2)
    b = outstanding(ticks - 1)
    available = stock + first + second - a - b
    produced = lots * ticks + growth * (ticks * (ticks - 1) // 2)
    return (available, a, b, lots + ticks * growth, growth,
            cards + 500 * produced, waste + 3 * produced + 6 * ticks)


def check_small():
    sample = (500, 262, 390, 4, 1, 2500, 27)
    assert workload.direct(sample, 1) == (244, 390, 518, 5, 1, 4500, 45)
    assert workload.direct(sample, 2) == (-12, 518, 646, 6, 1, 7000, 66)
    rates = set()
    for seed in range(32):
        state = workload.generate(seed)
        assert state == workload.generate(seed)
        assert type(state) is tuple and len(state) == len(workload.NAMES)
        assert all(type(v) is int and abs(v) <= 1000000 for v in state)
        rates.add(state[4])
        for ticks in (0, 1, 2, 3, 5, 9, 19, 61):
            actual = workload.direct(state, ticks)
            assert type(actual) is tuple and all(type(v) is int for v in actual)
            assert actual == ledger(state, ticks), (seed, ticks)
            assert sum(actual[:3]) == sum(state[:3])
    assert rates == {0, 1, 2}


def basis_map(function, ticks):
    # Recover the homogeneous matrix from numeric zero and basis inputs.
    size = len(workload.NAMES)
    zero = (0,) * size
    offset = function(zero, ticks)
    columns = []
    for i in range(size):
        unit = zero[:i] + (1,) + zero[i + 1:]
        output = function(unit, ticks)
        columns.append(tuple(a - b for a, b in zip(output, offset)))
    return tuple(zip(*columns, offset)) + (zero + (1,),)


def compose(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
                 for row in left)


def check_large():
    limit = 10**15
    remaining = limit
    power = basis_map(workload.direct, 1)
    total = basis_map(ledger, 0)
    assert max(abs(v) for row in power for v in row) <= 1000000
    while remaining:
        if remaining & 1:
            total = compose(power, total)
        remaining //= 2
        if remaining:
            power = compose(power, power)
        for matrix in (power, total):
            assert max(v.bit_length() for row in matrix for v in row) <= 108
    assert total == basis_map(ledger, limit)


if __name__ == "__main__":
    check_body()
    check_small()
    check_large()
