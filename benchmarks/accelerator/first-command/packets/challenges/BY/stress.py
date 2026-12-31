"""Place a single wide integer at different positions in a batch."""

import json


LIMIT = 10**15
CUBE = "sum(15*(i+1)*(j+1)*(k+1) for i in range(n) for j in range(n) for k in range(n))"
FOURTH = "sum(j-7*(i+1)*(i+1)*(i+1)*(i+1) for i in range(n) for j in range(n))"
TRIANGLE = (
    "sum(17*(j+1)*(k+1)-m for i in range(n) for j in range(i+1) "
    "for k in range(n) for m in range(n))"
)
FIVE = (
    "sum(i+j+k+p-q+1 for i in range(n) for j in range(n) "
    "for k in range(n) for p in range(n) for q in range(n))"
)
SMALL = "sum(i+1 for i in range(n))"
JOIN = "sum(x[1]*y[2]+x[3] for x in a for y in b if y[0]==x[0])"


def _encode(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _valid(label, records, sep=b"\n", final=True):
    raw = sep.join(_encode(job) for job, answer in records)
    expected = b"".join(_encode(answer) + b"\n" for job, answer in records)
    return label, raw + (sep if final else b""), expected


def _range(source, n, value):
    return ("ranges", source, {"n": n}), value


def cases():
    # Independent axes contribute factors of the triangular number.
    n = LIMIT - 3
    peak = _range(CUBE, n, 15 * (n * (n + 1) // 2) ** 3)

    n = LIMIT - 1
    powers = n * (n + 1) * (2 * n + 1) * (3 * n * (n + 1) - 1) // 30
    negative = _range(FOURTH, n, n * (n * (n - 1) // 2 - 7 * powers))

    # Summing j+1 over the triangular region gives a tetrahedral number.
    n = LIMIT - 7
    pairs = n * (n + 1) // 2
    weight = n * (n + 1) * (n + 2) // 6
    first = _range(TRIANGLE, n, n * pairs * (17 * weight - n * (n - 1) // 2))

    # Five axes, each with mean (n-1)/2, have net coefficient three.
    n = LIMIT
    last = _range(FIVE, n, n**5 * (3 * n - 1) // 2)

    # Opposite products cancel. Four matches each leave a charge of -3.
    tables = {"a": ((-2, 1000000, 0, -3), (-2, 1000000, 0, -3), (6, -1, 2, 0)),
              "b": ((-2, -1, -1000000, 0), (-2, 5, 1000000, 4), (0, 0, 42, 1))}
    joined = ("sum", JOIN, tables), -12
    schedule = (((0, 1, 1), (1, 0, -1)), ((1, 0, 3), (0, 1, -3)))
    # The state returns after four steps. Seven steps act like three.
    moved = ("step", "", ((3, -5), schedule, 7)), (0, -2)
    queries = ((0, 0), (1, 1), (1, LIMIT), (0, LIMIT - 1), (1, 1))
    # A full lap costs one. An odd walk pays one extra departure.
    walked = (("walk", "", ((1, 0), (1000000, -999999), queries)),
              ((0, 0), (0, -999999), (1, LIMIT // 2),
               (1, LIMIT // 2 - 1 + 1000000), (0, -999999)))

    small = tuple(_range(SMALL, i, i * (i + 1) // 2) for i in range(124))
    full = (walked, moved, joined) + small + (last,)

    badstep = ("step", "", ((3, -5), schedule, -1))
    badrow = ("sum", JOIN, {"a": tables["a"], "b": ((-2, 0, 7),)})
    badwalk = ("walk", "", ((0,), (1,), ((1, 1),)))
    return (
        _valid("alone", (peak,), final=False),
        _valid("middle", (joined, moved, negative, walked), sep=b"\r\n"),
        _valid("front", (first, small[0], small[1]), sep=b"\r\n", final=False),
        _valid("last", full),
        ("badtick", b"\n".join(map(_encode, (peak[0], joined[0], badstep))), None),
        ("shortrow", b"\r\n".join(map(_encode, (moved[0], negative[0], badrow))) + b"\r\n", None),
        ("badstart", _encode(badwalk) + b"\n" + _encode(last[0]) + b"\n", None),
        ("trailing", _encode(first[0]) + b" []\n", None),
    )
