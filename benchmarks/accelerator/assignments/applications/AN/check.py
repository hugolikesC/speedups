"""Check the literal rotation, pair counts and exact long-run bounds."""

import ast
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def check_body():
    source = workload.SOURCE
    assert source.isascii() and len(source) <= 1024
    assert source == source.strip() and "\t" not in source
    tree = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    direct = next(node for node in tree.body
                  if isinstance(node, ast.FunctionDef) and node.name == "direct")
    unpack, loop, result = direct.body
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert tuple(x.id for x in unpack.targets[0].elts) == workload.NAMES
    assert tuple(x.id for x in result.value.elts) == workload.NAMES
    assert tuple(map(ast.dump, ast.parse(source).body)) == tuple(map(ast.dump, loop.body))


def by_load(state, ticks):
    front, back, pieces, seconds = state
    # Number the releases from one. The first bin handles odd releases.
    odd = (ticks + 1) // 2
    even = ticks // 2
    delivered = front * odd + back * even
    elapsed = (2 * front + 5) * odd + (2 * back + 5) * even
    order = (front, back) if odd == even else (back, front)
    return order + (pieces + delivered, seconds + elapsed)


def compose(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(x * y for x, y in zip(row, col)) for col in columns)
                 for row in left)


def many_turns(ticks):
    # Handwritten one-turn affine map with an extra constant coordinate.
    block = ((0, 1, 0, 0, 0),
             (1, 0, 0, 0, 0),
             (1, 0, 1, 0, 0),
             (2, 0, 0, 1, 5),
             (0, 0, 0, 0, 1))
    result = tuple(tuple(int(i == j) for i in range(5)) for j in range(5))
    while ticks:
        if ticks & 1:
            result = compose(block, result)
        ticks //= 2
        if ticks:
            block = compose(block, block)
    return result


def main():
    check_body()
    assert workload.generate(0) == (12, 20, 0, 0)
    assert workload.direct((12, 20, 0, 0), 3) == (20, 12, 44, 103)
    states = []
    for seed in range(-8, 32):
        state = workload.generate(seed)
        assert type(state) is tuple and len(state) == len(workload.NAMES)
        assert state == workload.generate(seed)
        assert all(type(x) is int and 0 <= x <= 1000000 for x in state)
        states.append(state)
        for ticks in (0, 1, 2, 3, 8, 17, 30, 47):
            actual = workload.direct(state, ticks)
            assert type(actual) is tuple and all(type(x) is int for x in actual)
            assert actual == by_load(state, ticks), (state, ticks)
    assert any(a == b for a, b, _, _ in states)
    assert any(a > b for a, b, _, _ in states)
    assert any(a < b for a, b, _, _ in states)

    for ticks in (10**15 - 1, 10**15):
        matrix = many_turns(ticks)
        assert max(c.bit_length() for row in matrix for c in row) <= 53
        for state in states:
            vector = state + (1,)
            actual = tuple(sum(x * y for x, y in zip(row, vector)) for row in matrix)
            assert actual == by_load(state, ticks) + (1,)
            assert max(c.bit_length() for c in actual) <= 57


if __name__ == "__main__":
    main()
