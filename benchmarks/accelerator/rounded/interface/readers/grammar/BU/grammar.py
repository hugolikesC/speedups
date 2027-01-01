"""Distinguish a rounded term beside a division from one inside it."""


def examples():
    def job(body, n=17, **values):
        return f"sum({body} for x in range(n))", dict(n=n, **values)

    units = "((x-3)//5)"
    scaled = "((2*x-6)//10)"
    rows = [
        job("rate*((base-drop*x)//width)", base=37, drop=4, width=9, rate=25),
        job("rate*((base-drop*x)//width//1)", base=37, drop=4, width=9, rate=25),
        # The exponent acts on the divisor in one case and the quotient in the other.
        job("(x-3)//5**0"),
        job("((x-3)//5)**0//1"),
        # An empty range still requires both rounded lines to agree.
        job(f"{scaled}**0 + {units}", n=0),
        job(f"((2*x-5)//10)**0 + {units}", n=0),
    ]

    # Each adjustment vanishes. Moving it inside either operand of //
    # creates a nested division, even though the numerical price is unchanged.
    adjustments = (
        f"0*{scaled}",
        f"-({scaled} - {units})",
        f"{scaled}**(0) - 1",
        f"(x-x)*(-{units})**2",
        f"{units}**3 - {scaled}**3",
        f"({scaled} + 1)**0 - {units}**0",
    )
    for term in adjustments:
        rows.append(job(f"({term}) + fee*{units}", fee=9))
        rows.append(job(f"fee*((x-3 + ({term}))//5)", fee=9))
        rows.append(job(f"fee*((x-3)//(5 + ({term})))", fee=9))
    return tuple(rows)
