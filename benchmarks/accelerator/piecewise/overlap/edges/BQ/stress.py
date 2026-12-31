"""Each pair of excluded positions leaves the other factor unchanged."""


def cases():
    # The first factor excludes 0 and n-2, the second 1 and n-1.
    # The four exceptions alternate between products -15 and 44.
    n = 10**15
    a = ("if", "!=", 1, 2 - n, 0, 4, -3)
    b = ("if", "!=", -1, n, 1 - n, 5, 11)
    alternating = ("alternating", n, ("*", a, b), (n - 4) * 20 - 30 + 88)

    # Two adjacent pairs cover the final four positions. Both discriminants
    # are one. The first pair pays 1000000 each and the second pays 999999.
    n = 10**15 - 7
    a = ("if", "!=", 1, 7 - 2*n, (n - 4)*(n - 3), -1, 1_000_000)
    b = ("if", "!=", 1, 3 - 2*n, (n - 2)*(n - 1), 1, -999_999)
    adjacent = ("adjacent", n, ("*", a, b), -(n - 4) + 2 * (1_000_000 + 999_999))

    # Roots 3 and n-4 surround m-1 and m. Each outer exception adds
    # 999998 to the ordinary product and each inner one subtracts 999999.
    n = 10**9
    m, k = n // 2, 10**12
    a = ("if", "!=", -k, k*(n - 1), -3*k*(n - 4), -999_999, -1_000_000)
    b = ("if", "!=", 4*k, -4*k*(n - 1), 4*k*(m - 1)*m, -999_998, -999_997)
    nested = ("nested", n, ("*", a, b), n * 999_999 * 999_998 - 2)

    return alternating, adjacent, nested
