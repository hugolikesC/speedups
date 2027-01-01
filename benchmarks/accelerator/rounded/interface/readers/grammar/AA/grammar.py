"""Zeroth powers with rounded quantities that may cancel completely."""


def examples():
    def job(body, n=17, **params):
        return f"sum({body} for x in range(n))", {"n": n, **params}

    y = "((6*x-9)//15)"
    z = "((2*x-3)//5)"
    shifted = "((2*x-2)//5)"
    return (
        job(f"{y}**0"),
        job(f"-{y}**(0)"),
        job(f"(-{y})**((0)) - 1"),
        job(f"({y}-{z})**0", n=0),
        job(f"{y}**0 + {z}"),
        job(f"{z} + {y}**0"),
        job(f"(({y}+1)**3 - ({z}+1)**3)**0"),
        job(f"((x+{y})*(x-{y}) - x**2 + {z}**2)**0"),
        job(f"(factor*{y})**0", factor=0),
        job("((x*x - x**2 + rate*x + bias)//(x-x+step))**0",
            rate=-5, bias=11, step=7),
        job(f"1000000*{y}**0"),
        job(f"1000001*{y}**0"),
        # Removing either occurrence cannot erase a different floor line.
        job(f"{y}**0 + {shifted}"),
        job(f"{y}**0 + {shifted}**0"),
        job(f"({y}-{shifted})**0"),
        job(f"(({y}-{z})//3)**0"),
        job(f"4//({y}**0)"),
        # Degree and coefficient limits apply before raising to zero.
        job(f"(x**3*{y})**0"),
        job(f"(({y}**3-{z}**3)*x)**0"),
        job(f"(cost**3*cost*{y})**0", cost=10**15),
        job(f"(cost**3*cost*2*{y})**0", cost=10**15),
        job(f"((cost**2*(1+{y}))*(cost**2*(1-2*{y}+{y}**2)))**0", cost=10**15),
        job(f"{y}**(-0)"),
        job(f"{y}**power", power=0),
    )
