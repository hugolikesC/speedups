"""Packing and returning twin-tip display hooks for a row of wider stands."""

from random import Random


def examples(seed):
    """Stand x needs base + step*x hooks from its own shipment of whole packs."""
    rng = Random(seed)
    pack = rng.choice((6, 8, 10, 12, 16, 20, 24))
    order = dict(n=rng.randint(8, 36), base=rng.randint(12, 42),
                 step=rng.randint(1, 3), pack=pack)
    unit = rng.randint(15, 45)
    pricing = dict(order, price=pack*unit, credit=rng.randint(5, unit-1))
    handling = dict(order, wrap=rng.randint(8, 20), loose=rng.randint(1, 4))
    shelf = dict(order, pitch=rng.randint(15, 40))

    # Pick one pack per round trip to consecutive shelf positions.
    # For k packs, twice the sum of distances is pitch*k*(k+1) cm.
    # Flooring negative demand gives -k even for a partially used pack.
    walk = ("pitch * -((-base - step*x) // pack)"
            " * (1 - (-(base + x*step) // pack))")
    return (
        ("packs_to_order",
         "sum((base + step*x + pack - 1)//pack for x in range(n))",
         order.copy()),
        ("full_packs_recovered",
         "sum((base + step*x)//pack for x in range(n))",
         order.copy()),

        # Unused hooks go back into stock at a smaller credit in cents.
        ("net_cost_cents",
         "sum(price*((base + step*x + pack - 1)//pack)"
         " - credit*(pack*((step*x + pack + base - 1)//pack) - (base + step*x))"
         " for x in range(n))",
         pricing),
        # The return counter sees two tips per hook. Staff wrap full
        # packs and count any remaining individual hooks by hand.
        ("repacking_seconds",
         "sum(wrap*((2*base + 2*step*x)//(2*pack))"
         " + loose*(base + step*x - pack*((base + x*step)//pack))"
         " for x in range(n))",
         handling),

        # Compare unused hooks at each stand with its target reserve.
        ("squared_reserve_error",
         "sum( (pack * ((base + step*x + pack - 1) // pack)"
         " - (base + step*x + reserve)) ** 2 for x in range(n) )",
         dict(order, reserve=rng.randint(1, pack//2))),
        ("shelf_walk_cm", f"sum({walk} for x in range(n))", shelf.copy()),

        # One label per hook requires a second, distinct pack size.
        ("packs_and_label_sheets",
         "sum((base + step*x + pack - 1)//pack"
         " + (base + step*x + sheet - 1)//sheet for x in range(n))",
         dict(order, sheet=rng.choice((25, 50)))),
        # The second moment for walking distance needs degree four.
        ("squared_walk_cm2", f"sum(({walk})**2 for x in range(n))", shelf.copy()),
    )
