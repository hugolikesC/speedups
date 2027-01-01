"""Sum the planter orders along diagonals of equal shelf occupancy.

Write s=x+y for the boxes carried. Because the split kits travel past
the starters, the given xy coefficient is exactly twice the y² coefficient.
The cost becomes c[5]*s² + (c[3]-c[5])*x². Both sums have closed forms.
Each stock constraint becomes an integer bound on x at fixed s, even
when there is an odd pot left over. No floor-sum calls are necessary.
"""


def _moments(t):
    """Sums of squares and cubes from zero through t, inclusive."""
    pairs = t*(t+1)//2
    return pairs*(2*t+1)//3, pairs*pairs


def _stairs(t):
    """Sum of Q(j) for 0 <= j < t, where Q(j) sums squares through j."""
    square = t*t
    return square*(square-1)//12


def _double(t):
    """A two-step primitive. F(t) - F(t-2) = Q(t-1) by expansion."""
    return t*(t+2)*(t*t-1)//24


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    X, Y = width-1, height-1
    P = rules[0][2] // 2
    T = rules[1][2]
    S = rules[2][2]
    if not X:
        return c[5] * _moments(min(Y, S, P, T//2))[0]
    if not Y:
        return c[3] * _moments(min(X, S, T, P//2))[0]

    # 2x+y <= P, x+2y <= T and x+y <= S. At occupancy s,
    # max(0, s-Y, 2s-T) <= x <= min(s, X, P-s).
    # Comparing every lower bound with every upper bound yields the
    # last feasible occupancy k. Every smaller one is also attainable.
    k = min(S, X+Y, P, T, (P+Y)//2, (T+X)//2, (P+T)//3)
    k2, k3 = _moments(k)

    # First count all x through the upper endpoint. Its rising section
    # x <= s contributes (s+1)*s² and Q(s) on each diagonal.
    a = min(k, X, P//2)
    a2, a3 = (k2, k3) if a == k else _moments(a)
    boxes = a2 + a3
    starters = _stairs(a+1)

    if a < k:
        # A possible plateau x <= X ends where P-s drops below X.
        b = min(k, P-X)
        if b > a:
            b2, b3 = (k2, k3) if b == k else _moments(b)
            boxes += (X+1)*(b2-a2)
            starters += (b-a)*a2  # a == X on a nonempty plateau
        else:
            b, b2, b3 = a, a2, a3
        if b < k:
            # The upper endpoint is P-s on b < s <= k.
            boxes += (P+1)*(k2-b2) - (k3-b3)
            starters += _stairs(P-b) - _stairs(P-k)

    # Remove x below the lower endpoint. Until s passes u this count
    # is zero. It can then increase by one, and finally by two.
    u = min(Y, T//2)
    if u < k:
        v = min(k, T-Y)
        if v > u:
            # Here u == Y. The discarded counts run from 1 to v-u.
            u2, u3 = _moments(u)
            v2, v3 = (k2, k3) if v == k else _moments(v)
            boxes -= (v3-u3) - Y*(v2-u2)
            starters -= _stairs(v-u)
        else:
            v = u
            v2, v3 = _moments(v)
        if v < k:
            # Discard 2s-T choices, with sum Q(2s-T-1) of x².
            # The two-step difference handles either parity of T.
            boxes -= 2*(k3-v3) - T*(k2-v2)
            starters -= _double(2*k-T) - _double(2*v-T)

    return c[5]*boxes + (c[3]-c[5])*starters
