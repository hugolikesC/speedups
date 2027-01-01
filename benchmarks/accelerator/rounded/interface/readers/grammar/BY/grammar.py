"""Checks for multiplication of sparse cubics in x and a rounded value."""


def examples():
    y = "((3*x - 5)//7)"
    scaled = "((6*x - 10)//14)"

    def job(body, **fields):
        return f"sum({body} for x in range(n))", {"n": 19, **fields}

    return (
        # Isolate the four cubic slots, retaining the first rounded line.
        job(f"x**3 * {y}**0"),
        job(f"(x * {y}) * x"),
        job(f"{scaled} * (x * {y})"),
        job(f"{y}**2 * {scaled}"),
        # Signs, cross terms, and multiple contributions to the same key.
        job(f"-x**2 * {y} + x * (-{y})**2"),
        job(f"3*x**3 - 5*x*x*{y} + 7*x*{y}**2 - 11*{y}**3"),
        job(f"(1 + 2*x - 3*{y})**3"),
        job(f"(x + {y}) * (x*x - x*{y} + {y}**2)"),
        job(f"(x - {y}) * (x*x + x*{y} + {y}**2)"),
        job(f"(x*{y} - {scaled}*x) * (x*x + {y}**2) + x*{y}"),
        # Distinct symbolic slots survive even when y equals x or zero.
        job("x*(x//1)**2 - (x//1)*x**2"),
        job("x*x*(0//7) + 2*x*(0//7)**2"),
        # Final limits and cancellation before and within a product.
        job(f"rate*x*x*{y} - rate*x*{y}*{y}", rate=10**6),
        job(f"(rate*x*{y})*{y} - x*{y}**2", rate=10**6 + 1),
        job(f"x*({y} - {scaled})**2 + x*x*{scaled}"),
        job(f"(m**2*(x+{y}))*(m**2*(x*x-2*x*{y}+{y}**2))*0 + {y}", m=10**15),
        # The five degree-four products exceed the range even before subtraction.
        job(f"x**2*x**2 + {y}"),
        job(f"x**3*{y}"),
        job(f"(x*{y})*(x*{y}) - x**2*{y}**2"),
        job(f"x*{y}**3"),
        job(f"{y}**2*{scaled}**2"),
        # A coefficient too large, two distinct lines, and a nonlinear numerator.
        job(f"rate*x*({y}*{y})", rate=10**6 + 1),
        job(f"(x*{y}) * ((3*x - 4)//7)"),
        job("x*((x**2 + 3*x - 5)//7)**2"),
    )
