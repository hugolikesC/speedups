"""Integer columns picked out by almost integral vertical boundaries."""


def _walls(x, pairs):
    # Each pair means x-k <= column <= x+k after integer rounding.
    # Before rounding, both bounds almost include the next integer.
    # The number of pairs is fixed and never exceeds 24.
    rules = []
    for k in range(pairs - 1, -1, -1):
        a = 10**15 - 2*k
        b = a - 1
        rules.append((a, 0, a*(x+k+1) - 1))
        rules.append((-b, 0, -b*(x-k-1) - 1))
    return tuple(rules)


def _examples(n):
    # Use n congruent to 1 modulo 3, so 3*x+1 = n.
    d = 10**15
    x = (n-1)//3
    # On the single surviving column the cost (1+3*x-2*y)^3 becomes
    # (n-2*y)^3. Pairing y with n-y cancels every row except y = 0.
    full = ("Cancelling cubes in one column", n, n, _walls(x, 24),
            (1, 9, -6, 27, -36, 12, 27, -54, 36, -8), n**3)

    # The grid ends at column x. The last wall requires column >= x-1+1/d.
    # The sloping limits differ in slope by 1/(d*(d-1)). At column x
    # they require lo-1+1/d <= y <= hi+1-1/(d-1), leaving lo through hi.
    x = n-1
    lo, hi = n//7+1, n-n//9-1
    rules = ((-1, 0, 2-x),
             (d-1, -d, (d-1)*x - d*(lo-1) - 1),
             (2-d, d-1, (2-d)*x + (d-1)*(hi+1) - 1),
             (-d, 0, -d*(x-1) - 1))
    # The score is linear in y once x is fixed. Its sum uses the
    # midpoint of the inclusive row interval, which may be a half integer.
    count = hi-lo+1
    want = 13*count - (7*x + 999983*x*x)*((lo+hi)*count//2)
    last = ("Nearly parallel limits in the last column", n, n, rules,
            (13, 0, 0, 0, -7, 0, 0, -999983, 0, 0), want)

    # Tighten the first column immediately, then add looser walls. Two
    # sloping lines meet at (0, y). Their inclusive tie keeps that point.
    # A repeated wall and a tautology leave the score (1+x+y)^3 unchanged.
    y = n//2-3
    rules = tuple(reversed(_walls(0, 22))) + (
        (-d, d-1, (d-1)*y), (1-d, -d, -d*y), (d, 0, d-1), (0, 0, 0))
    first = ("One point on the first column", n, n-1, rules,
             (1, 3, 3, 3, 6, 3, 1, 3, 3, 1), (y+1)**3)

    # The initial walls leave only column 17. The final constraint moves
    # the real lower edge just past 17. At y = 20 the interval from
    # 17+1/d to 18-1/d is nonempty but contains no integer.
    rules = _walls(17, 23) + ((1, -1, 0), (-d, 0, -17*d-1))
    empty = ("Last wall rules out the remaining column", 37, 29, rules,
             (1, 0, 0, 0, 0, 0, 0, 0, 0, 0), 0)
    return full, last, first, empty


def cases():
    return _examples(10**15)
