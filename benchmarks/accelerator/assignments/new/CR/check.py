"""Check the fixed loop against an independent count by physical prop."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    assert type(NAMES) is tuple and len(set(NAMES)) == len(NAMES) == 7
    for name in NAMES:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert all(c.isalnum() or c in "_ (),+-*=\n" for c in SOURCE)
    lines = SOURCE.split("\n")
    assert 1 <= len(lines) <= 12 and all(line and line == line.strip() for line in lines)
    step = ast.parse(SOURCE)
    assert len(list(ast.walk(step))) <= 200
    assert all(n.id in NAMES for n in ast.walk(step) if isinstance(n, ast.Name))

    text = (HERE / "workload.py").read_text(encoding="ascii")
    fn = next(node for node in ast.parse(text).body
              if isinstance(node, ast.FunctionDef) and node.name == "direct")
    unpack, loop, result = fn.body
    assert isinstance(unpack, ast.Assign) and unpack.value.id == "state"
    assert tuple(x.id for x in unpack.targets[0].elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.get_source_segment(text, loop.iter) == "range(ticks)"
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(step)
    assert text.splitlines()[loop.lineno:loop.end_lineno] == ["        " + s for s in lines]
    assert isinstance(result, ast.Return) and tuple(x.id for x in result.value.elts) == NAMES


def by_identity(state, ticks):
    # Draws alternate between lead and partner. Fan i is drawn at i, i+5,
    # i+10 and so on. The odd queue length changes its role on every draw.
    draws = 2 * ticks
    final = []
    for i, old in enumerate(state[:5]):
        appearances = (draws + 4 - i) // 5
        leads = (appearances + 1 - i % 2) // 2
        final.append(old + appearances * (1 + state[5]) + leads)
    split = draws % 5
    subtotal = state[6] + sum(final) - sum(state[:5])
    return (*final[split:], *final[:split], state[5], subtotal)


def check_short():
    start = (10, 20, 30, 40, 50, 1, 5)
    assert direct(start, 1) == (30, 40, 50, 13, 22, 1, 10)
    assert direct(start, 3) == (22, 33, 42, 53, 15, 1, 20)
    assert direct(start, 5) == (15, 25, 35, 45, 55, 1, 30)

    count = 0
    for seed in (*range(-24, 24), 10**25, -10**25):
        state = generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(x) is int and 0 <= x <= 1_000_000 for x in state)
        assert state == generate(seed) and 0 <= state[5] <= 3
        for ticks in (0, 1, 2, 3, 4, 5, 6, 9, 10, 11, 27, 48, 99):
            answer = direct(state, ticks)
            assert type(answer) is tuple and all(type(v) is int for v in answer)
            assert answer == by_identity(state, ticks), (seed, ticks)
            count += 1
    return count


def apply(columns, vector):
    return tuple(sum(v * a for v, a in zip(vector, row)) for row in zip(*columns))


def check_long():
    # Infer the step on homogeneous coordinates from one literal tick only.
    d = len(NAMES)
    zero = (0,) * d
    basis = tuple(tuple(int(i == j) for i in range(d)) for j in range(d))
    offset = direct(zero, 1)
    step = tuple(tuple(a - b for a, b in zip(direct(u, 1), offset)) + (0,)
                 for u in basis) + (offset + (1,),)
    horizon = 10**15
    count = horizon - 4
    current = tuple(tuple(int(i == j) for i in range(d+1)) for j in range(d+1))
    block = step
    while count:
        if count & 1:
            current = tuple(apply(block, col) for col in current)
        count >>= 1
        if count:
            block = tuple(apply(block, col) for col in block)

    # Check all five possible queue alignments at the upper end.
    for ticks in range(horizon - 4, horizon + 1):
        assert max(abs(v) for col in current for v in col) == 3 * ticks
        for state in (zero, *basis, generate(0), generate(-1), generate(323)):
            got = apply(current, state + (1,))
            assert got == by_identity(state, ticks) + (1,)
            assert all(abs(v).bit_length() <= 53 for v in got)
        if ticks < horizon:
            current = tuple(apply(step, col) for col in current)
    assert (3 * horizon).bit_length() == 52
    assert (1_000_000 + 9 * horizon).bit_length() == 53


if __name__ == "__main__":
    check_body()
    cases = check_short()
    check_long()
    print(f"Matched the step, {cases} small states and all five final alignments.")
