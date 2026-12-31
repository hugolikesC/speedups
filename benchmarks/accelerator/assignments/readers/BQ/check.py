"""Recover expected affine rows from numeric examples chosen before parsing."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def verify(source, names, expected):
    assert source.isascii() and len(source) <= 1024
    assert all(abs(x) <= 10**6 for row in expected for x in row)
    actual = parse(source, names)
    assert type(actual) is tuple
    assert all(type(row) is tuple and all(type(x) is int for x in row)
               for row in actual)
    assert actual == expected, (source, names, actual, expected)


def example(rng, d):
    pool = ("W", "w", "w2", "n_0", "area", "b", "C", "e2", "u", "v")
    names = tuple(rng.sample(pool, d))
    points = [{key: int(i == j) for j, key in enumerate(names)}
              for i in range(-1, d)]
    lines = []
    # Each update increases the largest magnitude M to at most 6*M + 4.
    for _ in range(rng.randint(1, 6)):
        x, y = rng.sample(names, 2) if d > 1 else (names[0], names[0])
        u, v = rng.choices(names, k=2)
        k = rng.randint(-2, 2)
        kind = rng.randrange(11 if d > 1 else 8)
        lines.append((
            f"{x}={u}",
            f"{x} = -2*({u}-{v})+{k}",
            f"{x}-=({u}+{k})*2-{v}",
            f"{x} += {u}--2*{v}",
            f"{x} *= (1+{k})-2",
            f"{x}={u}*{k}+{v}-{k}*{u}",
            f"{x} = {k}",
            f"{x}=({u}-{v}+1)*({k}+1-2)",
            f"{x},{y}={y},{x}",
            f"{x} , {y} = {x}-{y}*{k}, ({u}+1)*-2",
            f"{x}, {y} = {u}+{v}, {v}-{u}",
        )[kind])
        # Model the chosen operation directly with numeric inputs. No
        # statement is read back from text to calculate these answers.
        for p in points:
            a, b = p[u], p[v]
            if kind == 0:
                p[x] = a
            elif kind == 1:
                p[x] = k + 2 * (b - a)
            elif kind == 2:
                p[x] += b - 2 * (a + k)
            elif kind == 3:
                p[x] += a + 2 * b
            elif kind == 4:
                p[x] *= k - 1
            elif kind == 5:
                p[x] = b
            elif kind == 6:
                p[x] = k
            elif kind == 7:
                p[x] = (k - 1) * (1 + a - b)
            elif kind == 8:
                p[x], p[y] = p[y], p[x]
            elif kind == 9:
                p[x], p[y] = p[x] - k * p[y], -2 * a - 2
            else:
                p[x], p[y] = a + b, b - a
    origin, *basis = points
    expected = tuple(tuple(p[key] - origin[key] for p in basis) + (origin[key],)
                     for key in names)
    source = "\n".join(lines)
    verify(source, names, expected)
    return source, names


def boundaries():
    verify("x += 2\ny += x", ("x", "y"), ((1, 0, 2), (1, 1, 2)))
    verify("x,y=x+2,y+x", ("x", "y"), ((1, 0, 2), (1, 1, 0)))
    verify("a,b=b,a\nb-=a\nb*=1-(4*2-9)\na=2*b+a",
           ("a", "b"), ((4, -3, 0), (2, -2, 0)))
    verify("u,v,w = -1000000*(u+v+w+1),1000000*(u-v+w-1),-1000000+1000000*w",
           ("u", "v", "w"), ((-10**6,) * 4, (10**6, -10**6, 10**6, -10**6),
                             (0, 0, 10**6, -10**6)))
    verify("x=1000000*1000000*1000000*x-(1000000*1000000*1000000-1)*x",
           ("x",), ((1, 0),))
    verify("x= - 4\nx *= (2-2)\nx=-3 - - 2", ("x",), ((0, -1),))
    verify("y=(y*1024*1024*1024*1024-x)-y*1024*1024*1024*1024",
           ("x", "y"), ((1, 0, 0), (-1, 0, 0)))
    verify("u+=((-3+1)*(v-(w+2)))*(5-3)--4\nv*=(-2 - -3)*(4-(7-5))\n"
           "w=-4\nw -= -2*(u-v)", ("u", "v", "w"),
           ((1, -4, 4, 12), (0, 2, 0, 0), (2, -12, 8, 20)))
    names = tuple(f"r{i}" for i in range(10))
    rotated = names[1:] + names[:1]
    source = ",".join(names) + "=" + ",".join(rotated) + "\nr0,r9=r9,r0" * 11
    order = (0, 2, 3, 4, 5, 6, 7, 8, 9, 1)
    verify(source, names, tuple(tuple(int(i == j) for j in range(11)) for i in order))
    verify("x" + " " * 1021 + "=x", ("x",), ((1, 0),))


if __name__ == "__main__":
    boundaries()
    rng = Random(1731)
    blocks = {example(rng, 1 + i % 10) for i in range(400)}
    assert len(blocks) >= 300
    print("Passed ten fixed cases and", len(blocks), "distinct generated blocks")
