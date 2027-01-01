"""Power grouping in sums of rounded quantities."""


def examples():
    charge = "((2*x-1)//5)"
    y = "(x//3)"
    bodies = (
        f"{charge}**2",
        f"{charge} ** ( ( 2 ) )",
        f"-{charge}**(2)",
        f"(-{charge})**(2)",
        f"({charge}**2)**1",
        f"{charge}**2**1",
        f"{charge}**(2)**(1)",
        f"{charge}**(2**1)",
        f"({charge}**(2))**(2)",
        f"({charge}**3)**0",
        f"{charge}**3**0",
        f"{charge}**(+2)",
        f"{charge}**(02)",
        f"{charge}**(1+1)",
        f"{charge}**(4)",
        "(x//(-3)**2)**(3)",
        "(x//-3**2)**(3)",
        f"({y}**0)//7",
        f"(2*x//6)**(0) + {y}**3",
        f"({y}**1 + 1)**(3)",
        # A floor has height two. Each power adds one more level.
        *("(" * k + y + "**1)" * k for k in (22, 23)),
        # Including the base, these bodies have 160 and 161 pairs.
        *(y + "**" + "(" * k + "2" + ")" * k for k in (159, 160)),
    )
    return tuple((f"sum({body} for x in range(n))", {"n": 36}) for body in bodies)
