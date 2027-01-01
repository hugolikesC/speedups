"""Whole cartons of workbooks for separate workshop orders."""


def cases():
    # Book and delivery fees use the same carton count in different orders.
    split = ("sum(price*((books+growth*x+pack-1)//pack) + "
             "rise*x*((pack-1+x*growth+books)//pack) for x in range(n))")
    up = dict(n=7, books=14, growth=5, pack=12, price=1150, rise=3)
    # The third order fills two cartons exactly.
    bill = sum(q * (1150 + 3*i) for i, q in enumerate((2, 2, 2, 3, 3, 4, 4)))

    # Falling enrolment uses the negative floor of the negative demand.
    falling = "sum(-((+drop*x-books)//pack)*(price-cut*x) for x in range(n))"
    down = dict(n=7, books=45, drop=5, pack=15, price=1575, cut=7)
    reduced = sum(q * (1575 - 7*i) for i, q in enumerate((3, 3, 3, 2, 2, 2, 1)))

    # A quadratic rush premium per carton gives a cubic mixed term.
    rush = ("sum((price+fee*(x+1)**2)*((books+step*x+pack-1)//pack)"
            " for x in range(n))")
    late = dict(n=9, books=15, step=3, pack=9, price=1300, fee=5)
    urgent = 0
    for i in range(9):
        boxes, remainder = divmod(15 + 3*i, 9)
        urgent += (boxes + (remainder != 0)) * (1300 + 5*(i+1)*(i+1))

    return (
        ("Matching carton counts", split, up, bill),
        ("Declining orders", falling, down, reduced),
        ("Rush premium", rush, late, urgent),
        ("Different slopes", split.replace("x*growth", "x*(growth+1)"), up.copy(), None),
        ("Curved demand", falling.replace("drop*x", "drop*x**2"), down.copy(), None),
        ("Fourth degree", rush.replace("**2", "**3"), late.copy(), None),
    )
