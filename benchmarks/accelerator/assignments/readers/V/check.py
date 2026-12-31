"""Check the reader against handwritten numeric transformations."""

from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from reader import parse


def read(source, names):
    result = parse(source, names)
    assert type(result) is tuple and len(result) == len(names)
    for row in result:
        assert type(row) is tuple and len(row) == len(names) + 1
        assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    return result


def numeric(choices, names, point):
    # These rules operate solely on numeric inputs and instruction numbers.
    # They use simplified arithmetic, independently of the reader's grammar.
    values = dict(zip(names, point))
    d, n, f = values["desk"], values["Net20"], values["fee_3"]
    for choice in choices:
        if choice == 0:
            d, n = n, d
        elif choice == 1:
            n = n + 2 * f - 2 * d + 3
        elif choice == 2:
            f = f + 2 * d - 5
        elif choice == 3:
            d = -3 * d
        elif choice == 4:
            d, n, f = f + 1, d - 2 * n, n - d
        elif choice == 5:
            n = -7
        elif choice == 6:
            f = 9
        elif choice == 7:
            d = d + 4 * f + 2 * n + 8
        elif choice == 8:
            n, f = 3 - 2 * f, 2 * d - n
        else:
            f = 3 * d - 2 * n + 1
    values["desk"], values["Net20"], values["fee_3"] = d, n, f
    return tuple(values[name] for name in names)


def combinations():
    lines = (
        "desk, Net20 = Net20, desk",
        "Net20+=2*(fee_3-desk)+3",
        "fee_3 -= desk*-2 - -5",
        "desk *= (1 - 4) * (2 - 1)",
        "desk,Net20,fee_3=fee_3+1,desk-2*Net20,Net20-desk",
        "Net20=-7",
        "fee_3=(-2+3*2)*(desk+Net20)-4*(Net20+desk)+9",
        "desk=fee_3*(2*(3-1))-(-4-Net20)*2+desk",
        "Net20,fee_3=-2*fee_3--3,Net20+(Net20-desk)*(1-3)",
        "fee_3=desk*3-2*Net20+7-5+(-1)",
    )
    fields = ("desk", "Net20", "fee_3", "untouched")
    # Zero and the four unit points determine every entry of an affine map.
    probes = (
        (0, 0, 0, 0), (1, 0, 0, 0), (0, 1, 0, 0),
        (0, 0, 1, 0), (0, 0, 0, 1), (-83, 67, -13, 5),
    )
    for choices in product(range(10), repeat=3):
        shift = sum(choices) % len(fields)
        names = fields[shift:] + fields[:shift]
        source = "\n".join(lines[i] for i in choices)
        matrix = read(source, names)
        for point in probes:
            expected = numeric(choices, names, point)
            got = tuple(
                row[-1] + sum(c * value for c, value in zip(row, point))
                for row in matrix
            )
            assert got == expected, (source, names, point, matrix, expected)


def boundaries():
    assert read("x += 2\ny += x", ("x", "y")) == ((1, 0, 2), (1, 1, 2))
    assert read("x,y=x+2,y+x", ("x", "y")) == ((1, 0, 2), (1, 1, 0))
    assert read("x*=0\nx+=-1000000", ("x",)) == ((0, -1000000),)
    assert read("x = (((7))) * x - ((-2))", ("x",)) == ((7, 2),)
    assert read("x = 3-(2-(1-x))", ("x",)) == ((-1, 2),)

    # Intermediate terms greatly exceed the final coefficient bound.
    large = (
        "a = (a + 1) * 1000000 * 1000000 * 1000000 "
        "- a * (1000000 * 1000000 * 1000000) "
        "- 1000000 * 1000000 * 1000000 + b"
    )
    assert read(large, ("a", "b")) == ((0, 1, 0), (0, 1, 0))

    names = tuple("abcdefghij")
    rotation = "a,b,c,d,e,f,g,h,i,j=j,a,b,c,d,e,f,g,h,i"
    rows = read("\n".join([rotation] * 12), names)
    identity = tuple(tuple(int(i == j) for j in range(11)) for i in range(10))
    assert rows == identity[-2:] + identity[:-2]

    limits = (
        "a=-1000000*a+1000000*b-1000000*c+1000000*d-1000000*e"
        "+1000000*f-1000000*g+1000000*h-1000000*i+1000000*j-1000000"
    )
    first = (-1000000, 1000000) * 5 + (-1000000,)
    assert read(limits, names) == (first,) + identity[1:]
    assert read(limits + "\na *= -1", names) == (tuple(-v for v in first),) + identity[1:]


if __name__ == "__main__":
    combinations()
    boundaries()
