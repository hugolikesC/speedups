"""Check the literal loop, geometry and the four possible linear maps."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    module = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    fn, = (node for node in module.body
           if isinstance(node, ast.FunctionDef) and node.name == "direct")
    unpack, loop, result = fn.body
    assert isinstance(unpack, ast.Assign) and unpack.value.id == "state"
    assert tuple(node.id for node in unpack.targets[0].elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert isinstance(result, ast.Return)
    assert tuple(node.id for node in result.value.elts) == NAMES
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    tree = ast.parse(SOURCE)
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(tree)
    assert len(tree.body) == len(SOURCE.split("\n")) == 2
    assert len(list(ast.walk(tree))) <= 200
    for stmt in tree.body:
        assert isinstance(stmt, ast.Assign)
        keys = [node.id for node in stmt.targets[0].elts]
        assert len(set(keys)) == len(keys) == len(stmt.value.elts)
        for expr in stmt.value.elts:
            assert len(list(ast.walk(expr))) <= 48
    for node in ast.walk(tree):
        assert isinstance(node, (ast.Module, ast.Assign, ast.Tuple, ast.Name,
                                 ast.Load, ast.Store, ast.BinOp, ast.Add, ast.Sub))
        if isinstance(node, ast.Name):
            assert node.id in NAMES


def by_pixel_centres(state, ticks):
    # Rotate the four occupied corner pixels in doubled coordinates
    # about the display centre. Recover exclusive edges from their extrema.
    ox, oy, width, height, left, top, right, bottom = state
    turn = ticks % 4
    w, h = (height, width) if turn % 2 else (width, height)
    xs, ys = [], []
    for x in (left, right - 1):
        for y in (top, bottom - 1):
            dx = 2 * (x - ox) + 1 - width
            dy = 2 * (y - oy) + 1 - height
            u, v = ((dx, dy), (-dy, dx), (-dx, -dy), (dy, -dx))[turn]
            assert (u + w) % 2 == (v + h) % 2 == 1
            xs.append(ox + (u + w) // 2)
            ys.append(oy + (v + h) // 2)
    return ox, oy, w, h, min(xs), min(ys), max(xs) + 1, max(ys) + 1


def check_state(state):
    assert type(state) is tuple and len(state) == len(NAMES) == 8
    assert all(type(v) is int and abs(v) <= 1_000_000 for v in state)
    ox, oy, width, height, left, top, right, bottom = state
    assert ox <= left < right <= ox + width
    assert oy <= top < bottom <= oy + height
    for ticks in (0, 1, 2, 3, 4, 5, 10, 19, 32, 47):
        actual = direct(state, ticks)
        assert type(actual) is tuple and all(type(v) is int for v in actual)
        assert actual == by_pixel_centres(state, ticks), (state, ticks, actual)


def check_powers():
    # The body is linear. Check its columns without assuming valid geometry.
    d = len(NAMES)
    for ticks in range(1, 5):
        assert direct((0,) * d, ticks) == (0,) * d
        for i in range(d):
            basis = tuple(int(i == j) for j in range(d))
            column = direct(basis, ticks)
            assert all(abs(v) <= 2 for v in column)
            if ticks == 4:
                assert column == basis


def main():
    check_body()
    check_powers()
    for seed in range(-12, 20):
        state = generate(seed)
        assert state == generate(seed)
        check_state(state)
    for state in (
        (0, 0, 1, 1, 0, 0, 1, 1),
        (-13, 7, 13, 8, -13, 7, 0, 15),
        (17, -9, 8, 9, 24, -1, 25, 0),
        (-9, -6, 9, 6, -9, -6, -8, -1),
        (130, 44, 31, 23, 132, 45, 147, 64),
    ):
        check_state(state)
    print("Checked the source, four powers and 370 small layout examples")


if __name__ == "__main__":
    main()
