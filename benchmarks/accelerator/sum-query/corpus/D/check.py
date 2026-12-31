"""Check the declared query and compare the two implementations."""

import ast
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def check_source():
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    direct, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    result, = (s for s in ast.walk(direct) if isinstance(s, ast.Return))
    source = workload.SOURCE
    assert len(source) <= 800 and source.isascii() and source.splitlines() == [source]
    declared = ast.parse(source, mode="eval").body
    assert isinstance(declared, ast.Call) and isinstance(declared.args[0], ast.GeneratorExp)
    assert ast.dump(declared) == ast.dump(result.value)


def check(folders, lengths, expected=None):
    data = {"folders": folders, "lengths": lengths}
    literal = workload.direct(data)
    answer = workload.specialist(data)
    assert type(literal) is type(answer) is int
    if expected is not None:
        assert literal == expected, (literal, expected)
    assert answer == literal, (folders, lengths, answer, literal)


def examples():
    # Three documents fetch a 101-byte target twice and a 120-byte target once.
    folders = ((10, 2, 1, 99), (0, 1, 1, 10))
    lengths = ((2, 3, 421, 101), (7, 3, 120, 101), (3, 7, 101, 120))
    check(folders, lengths, 966)
    check((), lengths, 0)
    check(folders, (), 0)
    check((), (), 0)
    check(folders * 2, lengths * 3, 966 * 6)
    check(((9, -2, 1, 4), (9, 2, 0, 0)), lengths, 0)
    check(folders, ((1, 1, 0, -7), (1, 1, 0, 7)), 0)
    check(((0, -10**6, 0, 0),) * 2, ((0, 0, 0, 10**6),) * 3, -6 * 10**12)


def table(rng, count):
    values = (-10**6, -235, -1, 0, 1, 2, 41, 10**6)
    rows = []
    for _ in range(count):
        if rows and rng.randrange(4) == 0:
            rows.append(rng.choice(rows))
        else:
            rows.append(tuple(rng.choice(values) for _ in range(4)))
    rng.shuffle(rows)
    return tuple(rows)


if __name__ == "__main__":
    check_source()
    examples()
    rng = Random(47326)
    for _ in range(512):
        check(table(rng, rng.randrange(15)), table(rng, rng.randrange(18)))
    print("Passed the source check, hand examples and 512 random table pairs")
