"""Equal rational slopes with equal or nearly equal intercepts."""


def examples():
    rows = []

    def add(n, body, **values):
        rows.append((f"sum({body} for x in range(n))", {"n": n, **values}))

    for drift in (-1, 0, 1):
        shift = f"{drift:+d}" if drift else ""

        # A batch reaches capacity exactly at x = 1.
        add(24, "7*((step*x + base)//capacity) + "
            f"2*((3*(step*x + base){shift})//(3*capacity))",
            step=5, base=3, capacity=8)
        add(35, f"-((4*(2-3*x))//28)**2 + x*((2-3*x{shift})//7)")
        add(1, f"((x-x-6)//6) - ((-12{shift})//12)")

        # A line still counts when its polynomial contribution disappears.
        first = "((6*x-6)//15)"
        add(77, f"({first} - {first}) + ((2*x-2{shift})//5)")
        add(0, f"0*((-x)//3) + ((-3*x{shift})//9)")
        add(19, f"(x - ((2*x+10)//12)) * (2 + ((x+5{shift})//6)**(0))")

        # Both floors return x at every integer x. The intercept cross
        # products differ by one when the denominators differ by one.
        den = 10**15 - 1
        r = den + drift
        add(10**15, f"((den*x + den - 1)//den) - (({r}*x + {r-1})//{r})",
            den=den)

        # At slope -1/2 the intercepts are just above -1/2. When the
        # denominators differ by two, so do the intercept cross products.
        half = 10**15 // 2 - 1
        t = half + drift
        add(31, f"((1 - half*(x+1))//(2*half)) * ((1 - {t}*(x+1))//{2*t})",
            half=half)
    return tuple(rows)
