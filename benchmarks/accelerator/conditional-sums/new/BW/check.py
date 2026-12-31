"""Count sections in each footprint independently of the comprehension."""

import ast
import builtins
import inspect
from keyword import iskeyword
from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def syntax():
    source = workload.SOURCE
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert source.splitlines() == [source]
    (statement,) = ast.parse(source).body
    (function,) = ast.parse(inspect.getsource(workload.direct)).body
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(statement.value) == ast.dump(function.body[-1].value)
    names = {node.id for node in ast.walk(statement) if isinstance(node, ast.Name)}
    params = names - {"x", "range", "sum"}
    assert "n" in params and len(params) <= 64
    for name in params:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not iskeyword(name) and not hasattr(builtins, name)
    tests = [node for node in ast.walk(statement) if isinstance(node, ast.IfExp)]
    assert len(tests) == 3
    return params


def checked(seed, n, names):
    data = workload.generate(seed, n)
    assert type(data) is dict and set(data) == names and data["n"] == n
    assert data == workload.generate(seed, n)
    for name, value in data.items():
        assert type(name) is str and type(value) is int
        if name == "n":
            assert 0 <= value <= 10**15
        elif name.endswith(("_a", "_b", "_c")):
            assert abs(value) <= 10**30
        else:
            assert abs(value) <= 10**6
    assert (data["plaza_a"], data["stage_a"], data["gate_a"]) == (1, -1, 1)
    return data


def chord(n, center, squared):
    if squared < 0:
        return 0, 0
    reach = isqrt(squared)
    return max(0, center - reach), min(n, center + reach + 1)


def geometric(data):
    n = data["n"]
    p = -data["plaza_b"] // 2
    s = data["stage_b"] // 2
    # Subtract one from the stage's squared reach to exclude its rim.
    lo, hi = chord(n, p, p*p - data["plaza_c"])
    start, stop = chord(n, s, s*s + data["stage_c"] - 1)
    overlap = max(0, min(hi, stop) - max(lo, start))
    wide = hi - lo
    blocked = stop - start

    # Count available sides separately for wide and ordinary sections.
    wide_sides = 2 * wide - overlap
    street_sides = 2 * (n - wide) - (blocked - overlap)
    total = wide_sides * data["plaza"] + street_sides * data["street"]

    gate_sum = -data["gate_b"]
    gap_squared = gate_sum * gate_sum - 4 * data["gate_c"]
    gap = isqrt(gap_squared)
    assert gap * gap == gap_squared and (gate_sum - gap) % 2 == 0
    entrances = {(gate_sum - gap) // 2, (gate_sum + gap) // 2}
    total += data["carts"] * sum(0 <= point < n for point in entrances)
    if n >= 10**12:
        # Both types of unobstructed sections occur away from the gates.
        assert wide - overlap > 2 and n - wide - blocked + overlap > 2
        assert overlap > 0 and len(entrances) == 2
        assert data["plaza"] > data["street"]
    return total


def small(names):
    sizes = (*range(17), 22, 37, 61, 83, 99, 100, 101, 133, 206)
    trials = 0
    for seed in (None, -55, -2, 0, 1, 4, 7, 11, 31, 80, 91, 1024):
        for n in sizes:
            data = checked(seed, n, names)
            expected = geometric(data)
            result = workload.direct(data)
            assert type(result) is int and result == expected, (seed, n)
            trials += 1
    assert trials >= 180

    # The plaza includes sections 1 through 5. The stage blocks one
    # side at 3 through 5. Gates at 0 and 6 each add two cart permits.
    example = checked(1, 7, names)
    example.update(street=2, plaza=3, carts=2, plaza_b=-6, plaza_c=5,
                   stage_b=8, stage_c=-12, gate_b=-6, gate_c=0)
    assert workload.direct(example) == geometric(example) == 6 + 6 + 6 + 3 + 3 + 3 + 6


def large(names):
    for n in (10**12, 10**15 - 1, 10**15):
        for seed in (0, 1, 13, 35, 271, 2**62 - 1):
            data = checked(seed, n, names)
            answer = geometric(data)
            assert data["street"] * n <= answer <= 2 * data["plaza"] * n + 2 * data["carts"]
    assert workload.generate(2, 10**15) != workload.generate(3, 10**15)


if __name__ == "__main__":
    parameters = syntax()
    small(parameters)
    large(parameters)
