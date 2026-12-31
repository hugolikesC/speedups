"""Check the literal loop, interval geometry and large-chart arithmetic."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import SOURCE, direct, generate, specialist


def check_source():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    result, = (s for s in function.body if isinstance(s, ast.Return))
    expression, = ast.parse(SOURCE).body
    assert isinstance(expression, ast.Expr)
    assert ast.dump(expression.value) == ast.dump(result.value)
    assert len(expression.value.args[0].generators) == 4


def by_size(params):
    # Count the translations of each size instead of enumerating endpoints.
    n = params["n"]
    total = 0
    for width in range(1, n + 1):
        for height in range(1, n + 1):
            placements = (n + 1 - width) * (n + 1 - height)
            horizontal = width * params["across"]
            vertical = height * params["down"]
            thread = horizontal + vertical + horizontal + vertical + params["tails"]
            total += placements * thread
    return total


def split_axis(n):
    """Count intervals and their combined length by bisecting a strip."""
    if not n:
        return 0, 0
    half, odd = divmod(n, 2)
    count, length = split_axis(half)
    # Each crossing interval joins a suffix and a prefix of lengths 1..half.
    count = 2 * count + half * half
    length = 2 * length + half * half * (half + 1)
    if odd:
        # The extra cell creates one new interval of each length 1..n.
        count += n
        length += n * (n + 1) // 2
    return count, length


def by_halves(params):
    count, length = split_axis(params["n"])
    top = params["across"] * length * count
    side = params["down"] * length * count
    return top + top + side + side + count * count * params["tails"]


def check():
    check_source()
    for seed in range(-1609, 2411, 134):
        for n in range(9):
            params = generate(seed, n)
            assert params == generate(seed, n)
            assert set(params) == {"n", "across", "down", "tails"}
            assert params["n"] == n
            assert all(type(v) is int and 0 <= v <= 1000000 for v in params.values())
            plain = direct(params)
            fast = specialist(params)
            assert type(plain) is int and type(fast) is int
            assert plain == fast == by_size(params) == by_halves(params), params
    for seed in (-1, 0, 20, 420, 1765):
        for n in (10**12 - 1, 10**12):
            params = generate(seed, n)
            assert params["n"] == n
            answer = specialist(params)
            assert type(answer) is int and answer == by_halves(params), params


if __name__ == "__main__":
    check()
