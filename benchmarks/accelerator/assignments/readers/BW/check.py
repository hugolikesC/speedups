"""Compare inert assignment strings with hand-specified affine maps."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from reader import parse


def identity(width):
    return tuple(tuple(int(i == j) for j in range(width)) + (0,) for i in range(width))


def compose(before, after):
    # Ordinary homogeneous matrix multiplication, independent of the
    # reader's representation and arithmetic parser.
    unit = (0,) * len(before) + (1,)
    columns = tuple(zip(*before, unit))
    return tuple(tuple(sum(x * y for x, y in zip(row, col)) for col in columns)
                 for row in after)


def verify(source, names, expected):
    assert source.isascii() and 1 <= len(source) <= 1024
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12 and all(line and line[0].isalpha() for line in lines)
    assert all(abs(c) <= 1000000 for row in expected for c in row)
    matrix = parse(source, names)
    assert type(matrix) is tuple and len(matrix) == len(names)
    assert all(type(row) is tuple and len(row) == len(names) + 1 for row in matrix)
    assert all(type(c) is int for row in matrix for c in row)
    assert matrix == expected, (source, names, matrix, expected)


def check_compositions():
    names = ("qty", "box2", "loss", "stage_a")
    q, b, l, s = identity(4)
    # Each line has an explicit transform on the four input variables.
    samples = (
        ("qty += 2", ((1, 0, 0, 0, 2), b, l, s)),
        ("box2-=qty", (q, (-1, 1, 0, 0, 0), l, s)),
        ("loss *= -3", (q, b, (0, 0, -3, 0, 0), s)),
        ("qty, box2 = box2, qty", (b, q, l, s)),
        ("stage_a = qty*2 + box2-loss+1", (q, b, l, (2, 1, -1, 0, 1))),
        ("qty,box2,loss=box2-2,loss*3,qty+stage_a",
         ((0, 1, 0, 0, -2), (0, 0, 3, 0, 0), (1, 0, 0, 1, 0), s)),
        ("qty,box2,loss,stage_a = stage_a,qty,box2,loss", (s, q, b, l)),
        ("box2 = -2*(qty+loss)-(-3+1)", (q, (-2, 0, -2, 0, 2), l, s)),
        ("loss -= stage_a+box2*3-1", (q, b, (0, -3, 1, -1, 1), s)),
        ("stage_a *= (2 - 5)*-2", (q, b, l, (0, 0, 0, 6, 0))),
        ("qty = qty - qty + 3 * (-2 + 4)", ((0, 0, 0, 0, 6), b, l, s)),
        ("box2 = loss--2", (q, (0, 0, 1, 0, 2), l, s)),
        ("qty= -3*box2 + 1", ((0, -3, 0, 0, 1), b, l, s)),
        ("qty += qty", ((2, 0, 0, 0, 0), b, l, s)),
        ("stage_a=0*(qty-loss)+2*box2", (q, b, l, (0, 2, 0, 0, 0))),
        ("qty -= qty + stage_a", ((0, 0, 0, -1, 0), b, l, s)),
        ("loss, stage_a = 5, loss - 2 * stage_a",
         (q, b, (0, 0, 0, 0, 5), (0, 0, 1, -2, 0))),
        ("qty, box2 = qty+box2, qty-box2", ((1, 1, 0, 0, 0), (1, -1, 0, 0, 0), l, s)),
        ("stage_a = qty-(box2-(loss-stage_a))", (q, b, l, (1, -1, 1, -1, 0))),
        ("loss = 4 - (qty+2)*2", (q, b, (-2, 0, 0, 0, 0), s)),
        ("box2 += -2*qty + -4", (q, (-2, 1, 0, 0, -4), l, s)),
        ("qty *= 0", ((0, 0, 0, 0, 0), b, l, s)),
    )
    assert len({line for line, _ in samples}) ** 2 >= 300
    for first, initial in samples:
        verify(first, names, initial)
        for second, step in samples:
            verify(first + "\n" + second, names, compose(initial, step))

    # Check twelve-line flows, their intermediate maps, and a changed
    # input order. Every binding remains within the coefficient limit.
    permutation = (2, 0, 3, 1)
    shuffled = tuple(names[i] for i in permutation)
    for start in range(len(samples)):
        lines = []
        matrix = identity(4)
        for j in range(12):
            line, step = samples[(start + 5 * j) % len(samples)]
            lines.append(line)
            matrix = compose(matrix, step)
            assert max(abs(c) for row in matrix for c in row) <= 1000000
        source = "\n".join(lines)
        verify(source, names, matrix)
        reordered = tuple(tuple(matrix[i][k] for k in permutation) + (matrix[i][-1],)
                          for i in permutation)
        verify(source, shuffled, reordered)


def check_boundaries():
    names = ("v0", "v1", "v2", "v3", "v4", "v5", "v6", "v7", "v8", "v9")
    for width in range(1, 11):
        basis = identity(width)
        adjusted = (basis[0][:-1] + (-1000000,),) + basis[1:]
        verify("v0 += -1000000", names[:width], adjusted)
    basis = identity(10)
    verify("v0,v1,v2,v3,v4,v5,v6,v7,v8,v9=v9,v8,v7,v6,v5,v4,v3,v2,v1,v0",
           names, basis[::-1])
    # Adjacent extreme coefficients and a negative constant.
    wide = (1000000, -1000000) * 5 + (-1000000,)
    expected = (wide, wide) + basis[2:9] + (tuple(-v for v in wide),)
    verify("v0 = 1000000 * (v0-v1+v2-v3+v4-v5+v6-v7+v8-v9) - 1000000\n"
           "v9,v1 = v0 * -1,v0", names, expected)
    # The intermediate coefficient is much larger than one million.
    verify("v0 = (1000000*1000000*1000000*1000000 + 1)*v9 "
           "- v9*1000000*1000000*1000000*1000000 - 1000000",
           names, (basis[9][:-1] + (-1000000,),) + basis[1:])
    verify("v0" + " " * 1020 + "=7", ("v0",), ((0, 7),))
    verify("v0 = -1000000\nv0 = v0 * -1", ("v0",), ((0, 1000000),))
    verify("v0 -= -2 - -3 * (-4 + 7)", ("v0",), ((1, -7),))
    verify("v0 *= (2+3)*(4-5)+9", ("v0",), ((4, 0),))
    verify("v0 = -2 * (v1 - v2*3 + -4) * (27 - 24) + (v0 - v2)*-2",
           names[:3], ((-2, -6, 20, 24),) + identity(3)[1:])
    verify("v0=" + "1-(" * 15 + "v0" + ")" * 15, ("v0",), ((-1, 1),))


if __name__ == "__main__":
    check_compositions()
    check_boundaries()
