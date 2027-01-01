"""Repeated roots can select a single position or an entire rounded level."""


def _touch(var, root, relation, yes, no, scale=1):
    """Test scale times (var - root) squared against zero."""
    return ("if", var, relation, scale, -2 * scale * root,
            scale * root * root, yes, no)


def _squares(k):
    return k * (k + 1) * (2 * k + 1) // 6


def cases():
    limit = 10**15

    # The last index alone contributes. The floor is negative and its
    # numerator exceeds a machine word in magnitude at that position.
    last = limit - 1
    level = (-limit * last - 1) // 3
    endpoint = (
        "Only the final position touches zero", limit, -limit, -1, 3,
        _touch("x", last, "<=", ("*", "x", ("*", "y", "y")), 0),
        last * level**2,
    )

    # floor(-x/d) equals -4 from 3*d+1 through 4*d inclusive. Scaling
    # the negative square puts its constant term exactly at -10**30.
    d = 10**14 + 3
    plateau = (
        "A negative square touches a long descending plateau", 9*d+1, -1, 0, d,
        _touch("y", -4, ">=", ("*", "y", ("*", "x", "x")), 0, -(10**30 // 16)),
        -4 * (_squares(4*d) - _squares(3*d)),
    )

    # At r the level is s. The next two positions are the only ones at
    # s+1. The two adjacent selections have opposite weights.
    r, s = 9 * 10**14, 6 * 10**14
    weight = _touch("x", r, "==", 7, _touch("y", s+1, "!=", 0, -3))
    adjacent = (
        "Adjacent touches in different variables", limit, 2, 1, 3,
        ("*", weight, ("*", "x", "y")),
        7*r*s - 3*(2*r + 3)*(s+1),
    )

    # Even positions reach multiples of five, odd ones reach 5*k+3.
    # The unreachable root leaves the sum of indices intact. At 2*m
    # replace that one index by the square of the attained level.
    m = 10**14 + 19
    length = 3*m + 1
    attained = _touch("y", 5*m, "<", "x", ("*", "y", "y"), -1)
    skipped = (
        "One level attained and its neighbour skipped", length, 5, 1, 2,
        _touch("y", 5*m+1, ">", attained, 9876),
        length*(length-1)//2 - 2*m + (5*m)**2,
    )

    # The flat line stays on its root. The square (2*x-odd)**2 has a
    # half-integer root and never vanishes. Sum cubes minus the flat level.
    length = 6 * 10**14
    odd = limit - 1
    fixed = -((limit + 2) // 3)
    bill = ("-", ("*", "x", ("*", "x", "x")), "y")
    between = ("if", "x", ">", 4, -4*odd, odd**2, bill, 111)
    flat = (
        "An exact flat tie and an unattainable half step", length, 0, -limit, 3,
        _touch("y", fixed, "==", between, -77),
        (length*(length-1)//2)**2 - length*fixed,
    )

    # At x=0,1,2 the level is zero. At x=3,4,5,6 it is -1. Within
    # the second plateau only x=4 gets 13 in place of the usual -2.
    zero = _touch("y", 0, "<=", ("+", "x", 1), 0)
    below = _touch("y", -1, ">=", _touch("x", 4, "!=", -2, 13), 0, -1)
    small = (
        "A point inside a negative plateau", 37, -2, 5, 7,
        ("+", zero, below), 1 + 2 + 3 + 13 - 3*2,
    )
    return endpoint, plateau, adjacent, skipped, flat, small
