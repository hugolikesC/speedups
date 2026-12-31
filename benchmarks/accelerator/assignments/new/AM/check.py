"""Check the literal step and a separate two-week accounting formula."""

import ast
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (node for node in module.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    unpack, loop, result = function.body
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert tuple(n.id for n in unpack.targets[0].elts) == NAMES
    assert tuple(n.id for n in result.value.elts) == NAMES
    assert 3 <= len(NAMES) == len(set(NAMES)) <= 8
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert 1 <= len(SOURCE.split("\n")) <= 12
    block = ast.parse(SOURCE)
    assert ast.dump(block) == ast.dump(ast.Module(body=loop.body, type_ignores=[]))
    assert len(list(ast.walk(block))) <= 200


def by_pairs(state, ticks):
    if ticks == 0:
        return state
    a, b, old, stock, order, starts, sent, days = state
    pairs, odd = divmod(ticks, 2)
    made = pairs * (a + b) + odd * a
    curing = a if odd else b
    # Recover the remaining stock by conservation of pallets.
    ready = stock + old + made - curing - ticks * order
    # Closing stocks on odd and even weeks form two arithmetic progressions.
    first = stock + old - order
    second = first + a - order
    drift = a + b - 2 * order
    held = pairs * (first + second) + pairs * (pairs - 1) * drift
    held += odd * (first + pairs * drift)
    future, after = (b, a) if odd else (a, b)
    return (future, after, curing, ready, order, starts + made,
            sent + ticks * order, days + 7 * held)


def check_examples():
    horizons = (0, 1, 2, 3, 4, 7, 12, 25, 26, 51, 52, 53, 79)
    for seed in range(24):
        state = generate(seed)
        assert state == generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(x) is int and 0 <= x <= 1000000 for x in state)
        assert state[0] + state[1] == 2 * state[4]
        for ticks in horizons:
            actual = direct(state, ticks)
            assert actual == by_pairs(state, ticks), (seed, ticks)
            assert all(type(x) is int and x >= 0 for x in actual)
            assert actual[5] - actual[6] == actual[2] + actual[3]
        assert max(x.bit_length() for x in by_pairs(state, 10**15)) < 125

    # Break the production and shipment balance to expose any missing terms.
    size = len(NAMES)
    columns = [tuple(int(i == j) for i in range(size)) for j in range(size)]
    for vector in [(0,) * size, *columns, (4, 8, 1, -3, 9, -5, 2, 11)]:
        for ticks in horizons:
            assert direct(vector, ticks) == by_pairs(vector, ticks), (vector, ticks)
        for ticks in (10**15 - 1, 10**15):
            split = 10**14 + 1
            answer = by_pairs(vector, ticks)
            assert answer == by_pairs(by_pairs(vector, split), ticks - split)
            if vector in columns:
                assert max(map(abs, answer)) <= 7 * ticks * (ticks + 1) // 2
    return len(horizons) * (24 + len(columns) + 2)


if __name__ == "__main__":
    check_body()
    count = check_examples()
    print(f"Block matches the loop and {count} small comparisons passed")
