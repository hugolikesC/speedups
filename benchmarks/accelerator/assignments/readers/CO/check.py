"""Construct numeric assignment examples without interpreting the input text."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def verify(source, names, expected):
    assert len(source) <= 1024 and source.isascii()
    assert 1 <= len(source.splitlines()) <= 12
    answer = parse(source, names)
    assert type(answer) is tuple and len(answer) == len(names)
    for row in answer:
        assert type(row) is tuple and len(row) == len(names) + 1
        assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    assert answer == expected, (source, names, answer, expected)
    return answer


def focused():
    names = ("x", "y")
    verify("x += 2\ny += x", names, ((1, 0, 2), (1, 1, 2)))
    verify("x, y = x+2, y+x", names, ((1, 0, 2), (1, 1, 0)))
    verify("x,y=y,x\nx*=3\ny-=x", names, ((0, 3, 0), (1, -3, 0)))
    verify("x = -1000000*x + 1000000*y - 1000000", names,
           ((-1000000, 1000000, -1000000), (0, 1, 0)))
    verify("x += 1000000 * 1000000 * y - 1000000 * (1000000 * y)", names,
           ((1, 0, 0), (0, 1, 0)))
    verify("x = 0\nx -= -1000000\ny *= (4 - 6) * -3\nx = y - y", names,
           ((0, 0, 0), (0, 6, 0)))
    verify("x=2*(3-8)*(y--4)+1\ny=-3*x - -2", names,
           ((0, -10, -39), (0, 30, 119)))
    verify("y *= -1\nx=(x+y)*0 + -3 * -4\nx*=0", names,
           ((0, 0, 0), (0, -1, 0)))
    verify("x=1000000*1000000*(x-x)+9\nx*=(-2)*-2", ("x",), ((0, 36),))
    verify("Ax_2, b0, Z = Z, Ax_2, b0\nb0 -= (Z + Ax_2) * (3-5)",
           ("Z", "Ax_2", "b0"), ((0, 0, 1, 0), (1, 0, 0, 0), (2, 1, 2, 0)))
    labels = tuple("abcdefghij")
    source = "a,b,c,d,e,f,g,h,i,j = j,i,h,g,f,e,d,c,b,a"
    expected = tuple(tuple(int(i+j == 9) for j in range(10)) + (0,) for i in range(10))
    verify(source, labels, expected)
    long_row = "a=1000000*a-1000000*b+1000000*c-1000000*d+1000000*e-1000000*f+1000000*g-1000000*h+1000000*i-1000000*j+1000000"
    identity = tuple(tuple(int(i == j) for j in range(10)) + (0,) for i in range(10))
    verify(long_row, labels, ((1000000, -1000000)*5 + (1000000,),) + identity[1:])


def samples(rng, names):
    d = len(names)
    # Track the zero point, each basis point and two signed test states.
    points = [(0,) * d]
    points.extend(tuple(int(i == j) for j in range(d)) for i in range(d))
    points.extend(tuple(rng.randint(-1000, 1000) for _ in names) for _ in range(2))
    values = {name: list(col) for name, col in zip(names, zip(*points))}
    lines = []
    for _ in range(rng.randint(1, 10)):
        target, x, y = (rng.choice(names) for _ in range(3))
        c, b = rng.randint(-2, 2), rng.randint(-2, 2)
        kind = rng.randrange(9)
        a, u, v = values[target], values[x], values[y]
        if kind == 0 and d > 1:
            left = rng.sample(names, rng.randint(2, min(d, 4)))
            right = left[1:] + left[:1]
            lines.append(", ".join(left) + " = " + ",".join(right))
            values.update({t: values[s] for t, s in zip(left, right)})
        elif kind == 1 and d > 1:
            p, q = rng.sample(names, 2)
            lines.append(f"{p}, {q} = {q} + {c}, {p} - {q}")
            old_p, old_q = values[p], values[q]
            values[p] = [n + c for n in old_q]
            values[q] = [r - s for r, s in zip(old_p, old_q)]
        elif kind == 2:
            lines.append(f"{target} *= ({c} - {b}) * -2")
            values[target] = [2 * (b-c) * n for n in a]
        elif kind == 3:
            lines.append(f"{target}-={x}*{c} - {y}")
            values[target] = [p + r - c*q for p, q, r in zip(a, u, v)]
        elif kind == 4:
            lines.append(f"{target} += ({x} - {y}) * ({b}+{c})")
            values[target] = [p + (q-r)*(b+c) for p, q, r in zip(a, u, v)]
        elif kind == 5:
            lines.append(f"{target} = {b}*({x}+({c} - {y}))*-1 + {x}")
            values[target] = [p - b*(p+c-q) for p, q in zip(u, v)]
        elif kind == 6:
            lines.append(f"{target} = {x} - ({x} - {y}) + {c}")
            values[target] = [p + c for p in v]
        elif kind == 7:
            lines.append(f"{target} = {c}")
            values[target] = [c] * len(points)
        else:
            lines.append(f"{target}={x}+{b}*{y}-{c}")
            values[target] = [p + b*q - c for p, q in zip(u, v)]

        # Reject a generated example if any line exceeds the input contract.
        if any(abs(col[0]) > 1000000 or
               any(abs(n - col[0]) > 1000000 for n in col[1:d+1])
               for col in values.values()):
            return False

    matrix = []
    for name in names:
        col = values[name]
        matrix.append(tuple(v - col[0] for v in col[1:d+1]) + (col[0],))
    answer = verify("\n".join(lines), names, tuple(matrix))
    for j in (-2, -1):
        for name, row in zip(names, answer):
            value = row[-1] + sum(a*b for a, b in zip(row[:-1], points[j]))
            assert value == values[name][j]
    return True


def main():
    focused()
    rng = Random(41073)
    pool = ("px", "a1", "Grid_B", "X", "z_2", "k3", "X0", "R", "rx", "step9")
    count = 0
    for d in range(1, 11):
        for _ in range(48):
            count += samples(rng, tuple(rng.sample(pool, d)))
    assert count >= 300
    print("Verified", count, "constructed blocks and 12 focused cases.")


if __name__ == "__main__":
    main()
