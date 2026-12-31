"""Check symbolic rows against independently updated numeric examples."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


LABELS = ("east", "West", "line2", "floor_1", "port", "roof", "hub",
          "step12", "bin_A", "load9")


def check_example(source, names, expected):
    assert source.isascii() and len(source) <= 1024
    assert 1 <= len(source.splitlines()) <= 12
    result = parse(source, names)
    assert type(result) is tuple and len(result) == len(names)
    for row in result:
        assert type(row) is tuple and len(row) == len(names) + 1
        assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    assert result == expected, (source, names, result, expected)
    return result


def trial(rng, size):
    names = tuple(rng.sample(LABELS, size))
    # The origin and unit vectors determine any affine map. Extra probes
    # check the reconstructed map at unrelated signed input coordinates.
    inputs = [[0] * size]
    inputs.extend([int(i == j) for i in range(size)] for j in range(size))
    inputs.extend([rng.randint(-5000, 5000) for _ in names] for _ in range(2))
    probes = [point.copy() for point in inputs]
    lines = []
    for _ in range(rng.randint(1, 7)):
        i, j, k = (rng.sample(range(size), min(size, 3)) * 3)[:3]
        x, y, z = names[i], names[j], names[k]
        a, b = rng.randrange(3), rng.randrange(3)
        c, scale = rng.randrange(6), rng.randint(-2, 2)
        mode = rng.randrange(9)
        if mode == 0:
            lines.append(f"{x} = {scale}*{y}-({z} - {c})")
            for p in probes:
                p[i] = c + scale * p[j] - p[k]
        elif mode == 1:
            lines.append(f"{x} += ({y}-{c})*(2 - {a})")
            for p in probes:
                p[i] += (2 - a) * p[j] - (2 - a) * c
        elif mode == 2:
            lines.append(f"{x}-={y} - ({z} + -{c})")
            for p in probes:
                p[i] = p[i] - p[j] + p[k] - c
        elif mode == 3:
            lines.append(f"{x} *= 1 - ({a} + -{b})")
            for p in probes:
                p[i] *= b - a + 1
        elif mode == 4 and size >= 2:
            lines.append(f"{x},{y} = {y}, {x}--{c}")
            for p in probes:
                p[i], p[j] = p[j], c + p[i]
        elif mode == 5 and size >= 3:
            lines.append(f"{z}, {x},{y}= {y}-{a}, {z} - {y}, {x}*{scale}+{b}")
            for p in probes:
                p[i], p[j], p[k] = p[k] - p[j], b + scale * p[i], p[j] - a
        elif mode == 6:
            lines.append(f"{x} = ({a} - {b}) * {c} + {y} - {y}")
            for p in probes:
                p[i] = a * c - b * c
        elif mode == 7:
            lines.append(f"{x} = {y}*({b} - {a}) + ({z} - {c})*-1")
            for p in probes:
                p[i] = p[j] * b - p[j] * a - p[k] + c
        else:
            lines.append(f"{x} = -{c}")
            for p in probes:
                p[i] = -c

    source = "\n".join(lines)
    expected = tuple(tuple(probes[j + 1][i] - offset for j in range(size)) + (offset,)
                     for i, offset in enumerate(probes[0]))
    matrix = check_example(source, names, expected)
    for point, result in zip(inputs[-2:], probes[-2:]):
        assert [row[-1] + sum(x * y for x, y in zip(row, point))
                for row in matrix] == result
    return names, source


def check():
    rng = Random(812869)
    samples = {trial(rng, 1 + i % 10) for i in range(450)}
    assert len(samples) >= 300
    check_example("x += 2\ny += x", ("x", "y"), ((1, 0, 2), (1, 1, 2)))
    check_example("x, y = x+2, y+x", ("x", "y"), ((1, 0, 2), (1, 1, 0)))
    check_example("x,y=y,x\nx-=y\ny*=-2", ("x", "y"), ((-1, 1, 0), (-2, 0, 0)))
    check_example("x*=0\nx+= -7\nx=-7*x_constant", ("x", "x_constant"),
                  ((0, -7, 0), (0, 1, 0)))
    check_example("a = 1000000*a-1000000*b+1000000\nb = -1000000*b-1000000",
                  ("a", "b"), ((1000000, -1000000, 1000000), (0, -1000000, -1000000)))
    check_example("x=(1000000*1000000+1)*y-y*1000000*1000000-1000000",
                  ("x", "y"), ((0, 1, -1000000), (0, 1, 0)))
    check_example("\n".join(["x, y = y, x"] * 10 + ["y -= x", "x += y"]),
                  ("x", "y"), ((0, 1, 0), (-1, 1, 0)))
    reverse = tuple(tuple(int(j == 9 - i) for j in range(10)) + (0,) for i in range(10))
    check_example(", ".join(LABELS) + " = " + ",".join(reversed(LABELS)), LABELS, reverse)
    # The factor spans almost four words before cancelling.
    check_example("x=(x-y)*1000000*1000000*1000000*1000000*1000000*1000000"
                  "-(1000000*1000000*1000000*1000000*1000000*1000000)*(x-y)-y+3",
                  ("x", "y"), ((0, -1, 3), (0, 1, 0)))
    # The first parenthesis vanishes in the packed representation even
    # though its mathematical coefficients are nonzero.
    check_example("x=(x-65536*65536*y)+(65536*65536-1)*y",
                  ("x", "y"), ((1, -1, 0), (0, 1, 0)))
    print("Passed", len(samples), "distinct numeric trials and ten fixed checks.")


if __name__ == "__main__":
    check()
