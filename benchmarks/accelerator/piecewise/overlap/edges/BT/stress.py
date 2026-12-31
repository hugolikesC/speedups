"""Two nested pricing windows. Each total counts outside, shoulders and core."""


def cases():
    # The last 13 slots include both rims of the outer window.
    # Strict inner roots at last-9 and last-3 leave five discounted slots.
    n = 10**15
    last = n - 1
    outer = ("if", ">=", -1, 2*last - 12, -(last - 12)*last, -3, 2)
    inner = ("if", "<", 1, 12 - 2*last, (last - 9)*(last - 3), 5, 1)
    rim = ("rim", n, ("*", outer, inner), 2*(n - 13) - 3*8 - 15*5)

    # (2x+1)(6k+1-2x) is positive at 0 through 3k.
    # (3x-3k-1)(3x-6k+1) is nonpositive at k+1 through 2k-1.
    k = 100_000_000
    n = 10**9 + 7
    outer = ("if", ">", -4, 12*k, 6*k + 1, 4, -2)
    inner = ("if", "<=", 9, -27*k, (3*k + 1)*(6*k - 1), -5, 3)
    total = -6*(n - 3*k - 1) + 12*(2*k + 2) - 20*(k - 1)
    fractional = ("fractional", n, ("*", outer, inner), total)

    # The false arm of -2(x-m)(x-9m) <= 0 covers 8m-1 slots.
    # The square vanishes only at m+1, the first of those slots.
    m = 10**11
    n = 10*m + 1
    outer = ("if", "<=", -2, 20*m, -18*m*m, 7, -2)
    inner = ("if", "==", 1, -2*(m + 1), (m + 1)**2, 11, 3)
    total = 21*(2*m + 2) - 6*(8*m - 2) - 22
    tangent = ("tangent", n, ("*", outer, inner), total)

    return rim, fractional, tangent
