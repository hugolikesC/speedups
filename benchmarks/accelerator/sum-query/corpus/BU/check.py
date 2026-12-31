"""Use synthetic snapshots to check the query and the sorted frequency scan."""

import ast
import inspect
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, specialist


def check_source():
    assert SOURCE.isascii() and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    script = ast.parse(SOURCE)
    assert len(script.body) == 1 and isinstance(script.body[0], ast.Expr)
    result = ast.parse(inspect.getsource(direct)).body[0].body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(script.body[0].value) == ast.dump(result.value)


def compare(left, right, expected=None):
    data = {"counts": left, "counts2": right}
    direct_value = direct(data)
    answer = specialist(data)
    assert type(direct_value) is type(answer) is int
    assert answer == direct_value and answer >= 0
    assert expected is None or answer == expected
    assert data == {"counts": left, "counts2": right}
    return answer


def snapshot(rng, size, signed):
    choices = (0, 0, 1, 2, 5, 1000000)
    if signed:
        choices += (-1000000, -4, -1)
    rows = []
    for _ in range(size):
        fields = tuple(rng.choice(choices) for _ in range(3))
        if rng.randrange(3) == 0:
            incoming = rng.randint(-1000000 if signed else 0, 1000000)
        else:
            incoming = rng.choice(choices)
        rows.append(fields + (incoming,))
    if size > 2 and rng.randrange(2):
        rows[-1] = rows[0]
    rng.shuffle(rows)
    return tuple(rows)


def main():
    check_source()
    sample = ((7, 4, 1, 0), (8, 2, 5, 1), (50, 1, 1, 4))
    compare(sample, sample, 8)
    compare(sample, sample[::-1], 8)
    compare((), sample, 0)
    compare(sample, (), 0)
    compare((), (), 0)
    compare((sample[1],) * 2, (sample[1],) * 3, 0)
    left = ((9, 1, 0, 5), (9, 1, 0, 5), (9, 2, 1, -1))
    right = ((7, 0, 0, -2), (8, 3, 1, 5), (9, 2, 1, 3))
    compare(left, right, 19)
    compare(right, left, 10)
    compare(((0, 0, 0, 1000000),) * 2, ((0, 0, 0, -1000000),) * 3, 12000000)

    rng = Random(294705)
    for i in range(512):
        a = snapshot(rng, rng.randrange(19), i % 3 != 0)
        b = snapshot(rng, rng.randrange(19), i % 3 != 0)
        forward = compare(a, b)
        backward = compare(b, a)
        # Opposite positive gaps cancel to the signed difference for each pair.
        assert forward - backward == (
            len(b) * sum(row[3] for row in a) - len(a) * sum(row[3] for row in b)
        )
        if i % 8 == 0:
            same = compare(a, a)
            compare(a, tuple(reversed(a)), same)


if __name__ == "__main__":
    main()
