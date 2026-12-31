"""Conditional charges and credits with exact or nearly exact cancellation."""


def _case(label, n, text, tree, abc, defn=None, **rates):
    p = {"n": n, "a": abc[0], "b": abc[1], "c": abc[2]}
    if defn is not None:
        p.update(zip("def", defn))
    p.update(rates)
    return label, "sum(" + text + " for x in range(n))", p, (n, tree)


def cases():
    n = 10**15
    cap = 10**30
    million = 10**6
    x = "x"
    square = ("*", x, x)

    # Roots at n-2 and n. Only the first root belongs to the summation.
    p = (1, 2-2*n, n*(n-2))
    line = ("*", million, x)
    last = _case(
        "last-root", n,
        "(rate*x+fee if a*x*x+b*x+c<=0 else 0)-(rate*x if a*x*x+b*x+c<0 else 0)",
        ("-", ("if", "<=", *p, ("+", line, -million), 0),
              ("if", "<", *p, line, 0)), p, rate=million, fee=-million)

    # Opposite squares have exactly the same double root.
    r = n-1
    p, q = (1, -2*r, r*r), (-1, 2*r, -r*r)
    refund = _case(
        "full-refund", n,
        "(x*x if a*x*x+b*x+c != 0 else -11) + (11 if d*x*x+e*x+f == 0 else -1*x*x)",
        ("+", ("if", "!=", *p, square, -11),
              ("if", "==", *q, 11, ("*", ("*", -1, x), x))), p, q)

    p, q = (1, -11, 24), (-1, 17, -66)
    overlap = _case(
        "overlap", 15,
        "(x+4 if a*x*x+b*x+c<=0 else -2) - (4+x if d*x*x+e*x+f>=0 else -2)",
        ("-", ("if", "<=", *p, ("+", x, 4), -2),
              ("if", ">=", *q, ("+", 4, x), -2)), p, q)

    # Preserve the left-associated eighth power even when it cancels.
    p, q = (cap, -cap, 0), (-cap, cap, 0)
    fourth = ("*", ("*", square, x), x)
    eighth = fourth
    for _ in range(4):
        eighth = ("*", eighth, x)
    power = _case(
        "high-degree", n,
        "(x*x*x*x if a*x*x+b*x+c>0 else -1)*(x*x*x*x if d*x*x+e*x+f<0 else -1)"
        "-x*x*x*x*x*x*x*x",
        ("-", ("*", ("if", ">", *p, fourth, -1),
                   ("if", "<", *q, fourth, -1)), eighth), p, q)

    p, q = (1, 0, -25), (0, 1, -5)
    ordinary = ("+", ("*", 2, x), 1)
    nested = _case(
        "nested", 27,
        "(flat if a*x*x+b*x+c<0 else x if d*x*x+e*x+f==0 else 2*x+1)"
        "-(2*x+1 if a*x*x+b*x+c>0 else flat)",
        ("-", ("if", "<", *p, -8, ("if", "==", *q, x, ordinary)),
              ("if", ">", *p, ordinary, -8)), p, q, flat=-8)

    p, q = (-cap, 0, cap), (0, 0, 0)
    empty = _case(
        "empty", 0,
        "((-1000000 if d*x*x+e*x+f != 0 else -0) if a*x*x+b*x+c >= 0 else x - -3)"
        " - (0 if a*x*x+b*x+c>=0 else x+3)",
        ("-", ("if", ">=", *p, ("if", "!=", *q, -million, 0), ("-", x, -3)),
              ("if", ">=", *p, 0, ("+", x, 3))), p, q)

    # (2*x-2*k-1)^2-2 is negative at k and k+1. The credit shifts one slot.
    k = 10**14 + 17
    p = (4, -4*(2*k+1), (2*k+1)*(2*k+1)-2)
    q = (1, -2*k-3, (k+1)*(k+2))
    narrow = _case(
        "narrow", n,
        "((-3+x)*(x+2) if a*x*x+b*x+c<0 else 0)+(6+x-x*x if d*x*x+e*x+f<=0 else 0)",
        ("+", ("if", "<", *p, ("*", ("+", -3, x), ("+", x, 2)), 0),
              ("if", "<=", *q, ("-", ("+", 6, x), square), 0)), p, q)

    # The second predicate subtracts one and tests strictly below zero.
    p, q = (1, -11, 18), (1, -11, 17)
    charge = ("*", ("if", "<=", *p, million, -1), ("-", x, -million))
    credit = ("-", ("-", line, ("*", million, -million)), 1)
    residual = _case(
        "one-cent", 12,
        "(rate if a*x*x+b*x+c<=0 else -1)*(x-offset)"
        "-(rate*x-rate*offset-1 if d*x*x+e*x+f<0 else offset-x)",
        ("-", charge, ("if", "<", *q, credit, ("-", -million, x))),
        p, q, rate=million, offset=-million)
    return last, refund, overlap, power, nested, empty, narrow, residual
