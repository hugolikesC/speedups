"""Each factor chooses its own plane p*x + q*y + r.

The answer uses hand-derived run ends with Y/N choices in factor order.
No test or expression tree is evaluated to make the expected answer.
In a run, stepping by d adds a to y. The one large-divisor example
instead has explicit constant-height runs, so it can step by one.
"""

_M = 10**15
_PLANES = (
    ((2, 1, 3), (-4, 3, -5)),
    ((1, -3, 2), (3, 2, 7)),
    ((-2, 5, -11), (5, 1, 13)),
)


def _linear(p, q, r):
    return ("+", ("+", ("*", p, "x"), ("*", q, "y")), r)


def _series(x, y, dx, dy, count, planes):
    # Multiply (f+i*u)(g+i*v)(h+i*w), then use sums of 1, i, i², i³.
    (f, u), (g, v), (h, w) = (
        (p*x + q*y + r, p*dx + q*dy) for p, q, r in planes
    )
    tri = count*(count-1)//2
    squares = tri*(2*count-1)//3
    return (count*f*g*h + tri*(u*g*h + f*v*h + f*g*w)
            + squares*(u*v*h + u*g*w + f*v*w) + tri*tri*u*v*w)


def _case(label, a, b, d, tests, runs):
    factors = [("if", *test, _linear(*yes), _linear(*no))
               for test, (yes, no) in zip(tests, _PLANES)]
    f, g, h = factors
    expr = ("*", ("*", f, g), h) if a < 0 else ("*", f, ("*", g, h))
    dx, dy = (1, 0) if d == _M else (d, a)
    answer = lo = 0
    for hi, choices in runs:
        planes = [pair[choice == "N"] for pair, choice in zip(_PLANES, choices)]
        for x in range(lo, min(hi, lo + dx)):
            count = 1 + (hi-1-x)//dx
            answer += _series(x, (a*x+b)//d, dx, dy, count, planes)
        lo = hi
    return label, lo, a, b, d, expr, answer


def cases():
    m, k = _M, 10**13
    p = m-3
    # The double root is followed by a tied drop on the decreasing line.
    last = _case("Three final positions", -3, 2, 2, (
        ("x", "==", 1, -2*p, p*p),
        ("y", ">=", 0, 1, -((2-3*(p+1))//2)),
        ("x", "<", 1, -(2*p+1), (p-1)*(p+2)),
    ), ((p, "NYN"), (p+1, "YYY"), (p+2, "NYY"), (m, "NNN")))

    p = 5*k
    # The two excluded heights surround a five-position plateau.
    holes = _case("Split plateau between two holes", 1, 0, 5, (
        ("y", "==", 0, 1, -k),
        ("x", ">=", 0, 1, -p-2),
        ("y", "!=", 1, -2*k, k*k-1),
    ), ((p-5, "NNY"), (p, "NNN"), (p+2, "YNY"), (p+5, "YYY"),
        (p+10, "NYN"), (10*k+7, "NYY")))

    p = m//2
    # The first threshold is one unit above a multiple of m and is skipped.
    steep = _case("Jump over a threshold by a large step", m, -m, 1, (
        ("y", ">", 0, 1, -m*(p-1)-1),
        ("y", "<=", 0, 1, -m*(p+1)),
        ("x", ">=", -1, 2*p+3, -p*(p+3)),
    ), ((p, "NYN"), (p+1, "NYY"), (p+3, "YYY"), (p+4, "YNY"), (m, "YNN")))

    p, q = 3*k, 6*k
    # y = -1 - floor(2*x/3). Both included endpoint heights last two steps.
    down = _case("Negative staircase with two ties", -2, -1, 3, (
        ("x", "<=", 0, 1, -p),
        ("y", "<", 0, 1, 2*k+1),
        ("y", ">=", -1, -6*k-2, -(2*k+1)*(4*k+1)),
    ), ((p, "YNN"), (p+1, "YNY"), (p+2, "NNY"), (q+2, "NYY"), (9*k+3, "NYN")))

    p, q = (m+3)//3, (2*m+3)//3
    # Heights are -1 at zero, then 0, 1 and 2 starting at 1, p and q.
    broad = _case("One switch inside a long level", 3, -1, m, (
        ("x", ">", 0, 1, -p),
        ("y", "!=", 0, 1, 0),
        ("y", "==", 0, 1, -1),
    ), ((1, "NYN"), (p, "NNN"), (p+1, "NYY"), (q, "YYY"), (m, "YYN")))

    # The first factor takes its no arm on [4,23], the third at 10 and 24.
    small = _case("Single positions beside sign changes", 5, -8, 4, (
        ("x", ">", 1, -27, 92),
        ("y", "<", 0, 1, -11),
        ("x", "!=", 1, -34, 240),
    ), ((4, "YYY"), (10, "NYY"), (11, "NYN"), (24, "NNY"),
        (25, "YNN"), (79, "YNY")))
    return last, holes, steep, down, broad, small
