"""Check packed rows against arithmetic on independently constructed samples."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def check(names, body, expected):
    assert body.isascii() and len(body) <= 1024
    assert 1 <= len(body.splitlines()) <= 12
    actual = parse(body, names)
    assert type(actual) is tuple and len(actual) == len(names)
    for row in actual:
        assert type(row) is tuple and len(row) == len(names) + 1
        assert all(type(x) is int for x in row)
    assert actual == expected, (names, body, actual, expected)


def fixed():
    check(("x", "y"), "x += 2\ny += x", ((1, 0, 2), (1, 1, 2)))
    check(("x", "y"), "x, y = x+2, y+x", ((1, 0, 2), (1, 1, 0)))
    check(("p", "pp"), "pp,p=p,pp\np *= -3\npp-=p",
          ((0, -3, 0), (1, 3, 0)))
    check(("x", "y"), "x, y = -1000000*x+1000000*y-1000000, 1000000*x-1000000*y+1000000",
          ((-1000000, 1000000, -1000000), (1000000, -1000000, 1000000)))
    # Large intermediate coefficients cancel before a row is stored.
    check(("a", "b"),
          "a=1000000*1000000*1000000*b-b*(1000000*1000000*1000000)-7\nb+=a*-1",
          ((0, 0, -7), (0, 1, 7)))
    check(("a", "b"), "a=(65536*65536*b-a)*0 + a - -3", ((1, 0, 3), (0, 1, 0)))
    check(("x",), "x *= (2 - -3) * (-1 - 2)\nx = (x--1)*-1 - -2", ((15, 1),))
    check(("x",), "x=-1000000", ((0, -1000000),))
    check(("x",), "\n".join(["x -= -1"] * 12), ((1, 12),))
    long_name = "v" * 1022
    check((long_name,), long_name + "=0", ((0, 0),))
    names = tuple("s_" + str(i) for i in range(10))
    body = ",".join(names) + " = " + ", ".join(reversed(names))
    check(names, body, tuple(tuple(int(i + j == 9) for j in range(10)) + (0,)
                             for i in range(10)))
    body = "s_9=-1000000*(" + "+".join(names) + ")-1000000"
    untouched = tuple(tuple(int(i == j) for j in range(11)) for i in range(9))
    check(names, body, untouched + ((-1000000,) * 11,))


def matrix(names, samples):
    # The origin gives the offset. Each unit vector adds one coefficient.
    result = []
    for name in names:
        offset, *units = samples[name]
        result.append(tuple(v - offset for v in units) + (offset,))
    return tuple(result)


def generated(rng, d):
    names = tuple(rng.sample(("a", "a1", "a_1", "B", "b", "C9", "Row", "p", "pp", "Q_"), d))
    samples = {name: tuple(int(k == i + 1) for k in range(d + 1))
               for i, name in enumerate(names)}
    lines = []
    for _ in range(5):
        a, b, c = (rng.choice(names) for _ in range(3))
        x, y, z = samples[a], samples[b], samples[c]
        k, h = rng.randint(-3, 3), rng.randint(-3, 3)
        kind = rng.randrange(10)
        if kind == 0:
            line = f"{a} += {k}"
            samples[a] = tuple(t + k for t in x)
        elif kind == 1:
            line = f"{a} -= {b} - {c} + {k}"
            samples[a] = tuple(i - j + w - k for i, j, w in zip(x, y, z))
        elif kind == 2:
            line = f"{a} *= ({k} - {h}) * -1"
            samples[a] = tuple(t * (h - k) for t in x)
        elif kind == 3:
            line = f"{a} = ({k} - {h}) * ({b} - ({c} - {k})) + {h} * {c}"
            samples[a] = tuple((k - h) * (j - w + k) + h * w for j, w in zip(y, z))
        elif kind == 4:
            line = f"{a} = {b} * {k} - {h} + 2 * {c}"
            samples[a] = tuple(j * k + w * 2 - h for j, w in zip(y, z))
        elif kind == 5:
            line = f"{a} = {k} * ({b} + {c}) - ({c} + {b}) * {k} + {a}"
            samples[a] = x
        elif kind == 6:
            line = f"{a} = {h}"
            samples[a] = (h,) * (d + 1)
        elif kind == 7 and len({a, b, c}) == 3:
            line = f"{a}, {b}, {c} = {b} + {k}, {c} - {a}, {a} + {b}"
            samples[a] = tuple(j + k for j in y)
            samples[b] = tuple(w - i for i, w in zip(x, z))
            samples[c] = tuple(i + j for i, j in zip(x, y))
        elif a != b:
            line = f"{b}, {a} = {a}, {b}"
            samples[b], samples[a] = x, y
        else:
            line = f"{a} = {c}"
            samples[a] = z
        lines.append(line.replace(" ", " " * rng.randrange(4)))
        assert all(abs(v) <= 10**6 for row in matrix(names, samples) for v in row)
    body = "\n".join(lines)
    check(names, body, matrix(names, samples))
    return body


if __name__ == "__main__":
    fixed()
    random = Random(73129)
    bodies = {generated(random, 1 + i % 10) for i in range(600)}
    assert len(bodies) >= 300
    print("12 fixed checks and", len(bodies), "distinct generated blocks passed")
