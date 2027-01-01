"""Divisor signs after changing units, grouping terms and cancelling them."""


def examples():
    def job(body, n=24, **rates):
        return "sum(" + body + " for x in range(n))", dict(n=n, **rates)

    return (
        # A whole-pack order and the same quotient with both signs reversed.
        job("(base + step*x + pack - 1)//pack", base=17, step=3, pack=8),
        job("(-base - step*x - pack + 1)//(-pack)", base=17, step=3, pack=8),

        # Preserve the first units. Every occurrence needs a positive divisor.
        job("(2*x - 4)//(-2 * -3) + (x - 2)//3"),
        job("(4 - 2*x)//(-2 * 3) + (x - 2)//3"),
        job("(x - 2)//3 + (4 - 2*x)//(2 * -3)"),
        job("(x - 2)//3 + ((2 - x)//(-3))**0"),
        job("(x - 2)//3 + 0*(0//(3 - 3))"),

        # The same per-trip calculation on each side of a zero net rate.
        job("(5*x + 7)//(paid - rebate)", paid=8, rebate=7),
        job("(5*x + 7)//(paid - rebate)", paid=8, rebate=8),
        job("(5*x + 7)//(paid - rebate)", paid=8, rebate=9),
        job("(x + 2) // - adjustment", adjustment=-5),
        job("(x + 2) // + adjustment", adjustment=-5),

        # A leading minus binds outside a power unless grouped with the base.
        job("(x + 1)//-3**2"),
        job("(x + 1)//(-3)**2"),
        job("(x + 1)//-0**0"),
        job("(x + 1)//(-0)**0"),

        # Cancel variable terms exactly, or leave an unsupported divisor.
        job("x//(x*x - x**2 + 1)"),
        job("x//(x*x - x**2 - 1)"),
        job("x//(x*x - x**2)", n=0),
        job("x//(x**2)"),
        job("x//(-1 / 2)"),

        # The positive magnitude limit is inclusive even after negation.
        job("(x - 1)//(0 - rate)", rate=-(10**15)),
        job("(1 - x)//rate", rate=-(10**15)),
        job("(x - 1)//(1 - rate)", rate=-(10**15)),
    )
