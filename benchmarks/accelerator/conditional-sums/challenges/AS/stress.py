"""Degree-eight product trees for conditional totals."""

_X = "x"
_H = 10**15
_BOUND = 10**30


def _product(head, *rest):
    for item in rest:
        head = ("*", head, item)
    return head


def _peak():
    source = (
        "sum((premium if a*x*x + b*x + c == 0 else base) "
        "* x * x * x * x * x * x * x * x for x in range(n))"
    )
    k = _H - 2
    params = dict(n=_H, premium=1000000, base=-1000000, a=-1, b=2*k, c=-k*k)
    rate = ("if", "==", -1, 2*k, -k*k, 1000000, -1000000)
    return "peak", source, params, (_H, _product(rate, *([_X]*8)))


def _empty():
    source = (
        "sum((x + 1) * ((x - 2) * ((x + 3) * ((x - 4) * ((x + 5) * "
        "((x - 6) * ((x + 7) * (x - -8 if a*x*x + b*x + c != 0 else x - 9))))))) "
        "for x in range(n))"
    )
    params = dict(n=0, a=_BOUND, b=-_BOUND, c=0)
    tree = ("if", "!=", _BOUND, -_BOUND, 0, ("-", _X, -8), ("-", _X, 9))
    for j in range(7, 0, -1):
        tree = ("*", ("+" if j % 2 else "-", _X, j), tree)
    return "empty", source, params, (0, tree)


def _bands():
    source = (
        "sum((2*x + 1 if aa*x*x + ab*x + ac <= 0 else 1 - 2*x) * "
        "(3*x + 2 if ba*x*x + bb*x + bc > 0 else 2 - 3*x) * "
        "(4*x + 3 if ca*x*x + cb*x + cc == 0 else 3 - 4*x) * "
        "(5*x + 4 if da*x*x + db*x + dc != 0 else 4 - 5*x) * "
        "(6*x + 5 if ea*x*x + eb*x + ec < 0 else 5 - 6*x) * "
        "(7*x + 6 if fa*x*x + fb*x + fc >= 0 else 6 - 7*x) * "
        "(8*x + 7 if ga*x*x + gb*x + gc < 0 else 7 - 8*x) * "
        "(9*x + 8 if ha*x*x + hb*x + hc > 0 else 8 - 9*x) for x in range(n))"
    )
    params = dict(n=23, aa=1, ab=-4, ac=3, ba=-1, bb=6, bc=-8,
                  ca=1, cb=-8, cc=15, da=-1, db=10, dc=-24,
                  ea=1, eb=-12, ec=35, fa=-1, fb=14, fc=-48,
                  ga=1, gb=-16, gc=63, ha=-1, hb=18, hc=-80)
    factors = []
    for j, op in enumerate(("<=", ">", "==", "!=", "<", ">=", "<", ">"), 1):
        sign = 1 if j % 2 else -1
        scaled = ("*", j+1, _X)
        factors.append(("if", op, sign, -sign*(2*j+2), sign*j*(j+2),
                        ("+", scaled, j), ("-", j, scaled)))
    return "bands", source, params, (23, _product(*factors))


def _invoice():
    source = (
        "sum((9 if a*x*x + b*x + c > 0 else (4 if d*x*x + e*x + f == 0 else -7)) "
        "* (x + 1) * 2 * (x + 2) * 3 * (x + 3) * 4 * (x + 4) * 5 "
        "* (x + 5) * 6 * (x + 6) * 7 * (x + 7) * 8 * (x + 8) * 9 "
        "+ packing - rebate + rent - refund + tax for x in range(n))"
    )
    params = dict(n=_H-1, a=-1, b=14, c=-40, d=0, e=1, f=-10,
                  packing=77, rebate=9, rent=13, refund=2, tax=6)
    tree = ("if", ">", -1, 14, -40, 9, ("if", "==", 0, 1, -10, 4, -7))
    for j in range(1, 9):
        tree = _product(tree, ("+", _X, j), j+1)
    for op, fee in zip("+-+-+", (77, 9, 13, 2, 6)):
        tree = (op, tree, fee)
    return "invoice", source, params, (_H-1, tree)


def _balance():
    source = (
        "sum((x*x*x*x - (x*x)*(x*x) + offset) * "
        "((x + 1)*(x - 1) if a*x*x + b*x + c < 0 else "
        "(x*x + 3 if d*x*x + e*x + f > 0 else -2)) "
        "* (x*x - x*fee) for x in range(n))"
    )
    k = _H - 3
    params = dict(n=_H, a=1, b=-2*k-1, c=k*(k+1), d=0, e=-1, f=k, offset=19, fee=-6)
    square = ("*", _X, _X)
    left = ("+", ("-", _product(_X, _X, _X, _X), ("*", square, square)), 19)
    middle = ("if", "<", 1, -2*k-1, k*(k+1), ("*", ("+", _X, 1), ("-", _X, 1)),
              ("if", ">", 0, -1, k, ("+", square, 3), -2))
    right = ("-", square, ("*", _X, -6))
    return "balance", source, params, (_H, _product(left, middle, right))


def _capacity():
    source = (
        "sum((tier*x*x + shift if a*x*x + b*x + c >= 0 else x - -12) "
        "* (x*x + 2*x + 3) * ((x + 1)*(x + 2)*(x + 3)*(x + 4) "
        "if d*x*x + e*x + f != 0 else -1000000) for x in range(n))"
    )
    params = dict(n=73, tier=1000000, shift=-1000000, a=-_BOUND,
                  b=_BOUND, c=_BOUND, d=1, e=-18, f=81)
    first = ("if", ">=", -_BOUND, _BOUND, _BOUND,
             ("+", _product(1000000, _X, _X), -1000000), ("-", _X, -12))
    second = ("+", ("+", ("*", _X, _X), ("*", 2, _X)), 3)
    third = ("if", "!=", 1, -18, 81,
             _product(*(("+", _X, i) for i in range(1, 5))), -1000000)
    return "capacity", source, params, (73, _product(first, second, third))


def _conveyors():
    source = (
        "sum((x*x - 4 if a*x*x + b*x + c <= 0 else "
        "x + 6 if d*x*x + e*x + f == 0 else 8 - x*x) "
        "* (x*(x + 2)) * (x*(x*(x*x - 7)) + 3) for x in range(n))"
    )
    params = dict(n=25, a=2, b=-10, c=7, d=1, e=-17, f=60)
    square = ("*", _X, _X)
    rate = ("if", "<=", 2, -10, 7, ("-", square, 4),
            ("if", "==", 1, -17, 60, ("+", _X, 6), ("-", 8, square)))
    area = ("*", _X, ("+", _X, 2))
    bins = ("+", ("*", _X, ("*", _X, ("-", square, 7))), 3)
    return "conveyors", source, params, (25, _product(rate, area, bins))


def _waiver():
    source = (
        "sum(-3 * (x*x*x - 1)*(x*x*x + 2)*(x*x - 9) "
        "if a*x*x + b*x + c >= 0 else "
        "(stock - x*x*x*x)*(stock + x*x*x*x) - 5 for x in range(n))"
    )
    k = _H - 5
    params = dict(n=_H, a=-1, b=2*k+2, c=-k*(k+2), stock=-987654)
    cube = _product(_X, _X, _X)
    fourth = ("*", cube, _X)
    yes = _product(-3, ("-", cube, 1), ("+", cube, 2), ("-", ("*", _X, _X), 9))
    no = ("-", ("*", ("-", -987654, fourth), ("+", -987654, fourth)), 5)
    tree = ("if", ">=", -1, 2*k+2, -k*(k+2), yes, no)
    return "waiver", source, params, (_H, tree)


def cases():
    return (_peak(), _empty(), _bands(), _invoice(),
            _balance(), _capacity(), _conveyors(), _waiver())
