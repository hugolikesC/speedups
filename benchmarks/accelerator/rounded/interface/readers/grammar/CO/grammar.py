"""Direction of subtraction before and after expanding scaled charges."""


def examples():
    def job(body, **params):
        return f"sum({body} for x in range(n))", {"n": 31, **params}

    charge = "rate*((x+4)//5)"
    fees = {"base": 240, "rate": 9}
    y = "((2*x-3)//5)"
    scaled = "((6*x-9)//15)"
    square = f"(x-{y})**2"

    # Multiplying these factors in either order gives the expanded cubic.
    # At k = 10**15 each final coefficient has magnitude 10**60.
    quadratic = "(k**2 * (1 + x**2 - 2*x))"
    linear = "(k**2 * (1 + x))"
    expanded = "(k**2 * k**2 * (1 - x - x**2 + x**3))"

    return (
        job(f"base - {charge}", **fees),
        job(f"{charge} - base", **fees),
        job(f"(base - {charge}) * x", **fees),
        job(f"x*base - x*{charge}", **fees),
        job(f"10 - x - 3*{y}"),
        job(f"10 - (x - 3*{y})"),
        job(f"-2*{square} + 3*{y}"),
        job(f"(-2*(x-{y}))**2 + 3*{y}"),
        job(f"(x-{y})**3 - (x**3 - 3*x**2*{y} + 3*x*{y}**2 - {y}**3)"),
        job(f"{y} - 2*{scaled}"),
        job(f"{scaled} - 2*{y}"),
        job("(x*x - (x-1)**2)//2 - (2*x-1)//2"),
        job(f"1000001*{y} - {y}"),
        job(f"{y} - 1000001*{y}"),
        job(f"1000002*{y} - {y}"),
        job(f"{y} - 1000002*{y}"),
        job(f"{quadratic}*{linear} - {expanded} + x//3", k=10**15),
        job(f"{expanded} - {linear}*{quadratic} + x//3", k=10**15),
        job(f"{y} - {scaled} + (6*x-8)//15"),
        job(f"({y} - {scaled} + x)//5"),
        job(f"({square} - {square}) * x**2"),
        job(f"{square} * x**2 - {square} * x**2"),
        job("(2*x-3)//(3 - (5 - 2))"),
        job("(2*x-3)//(3 - (5 - 4))"),
    )
