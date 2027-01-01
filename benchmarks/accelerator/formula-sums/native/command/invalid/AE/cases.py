"""Nonpolynomial charges and mistyped arithmetic or comparison operators."""


def cases(seed):
    n = 12 + seed % 17
    cut = 3 + (seed // 3) % 7
    divisor = 2 + (seed // 5) % 4

    # A single floor of an affine numerator by a fixed divisor is allowed.
    # True division, remainders and these other floor shapes are not.
    for charge in (
        f"(x + 1) / {divisor}",
        f"x % {divisor}",
        f"(x**2 + 1) // {divisor}",
        f"(x + {cut}) // (x + 1)",
        f"((x // {divisor}) + 1) // 2",
        "(x + 1)**-1",
        "2**x",
        f"abs(x - {cut})",
    ):
        yield f"sum({charge} for x in range(n))", {"n": n}

    for charge in ("x ^ 2", "x *** 2", "x */ 2", "x +* 2", "x /// 2"):
        yield f"sum({charge} if x < cut else 0 for x in range(n))", {
            "n": n, "cut": cut
        }

    for op in ("=", "=>", "=<", "<>", "===", "! ="):
        yield f"sum(x for x in range(n) if x {op} cut)", {"n": n, "cut": cut}
