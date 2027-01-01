"""Service hall ticket display test budgets in cents."""


def cases():
    plans = dict(n=5, fixed=3, gain=100, area=400, bay=600, cents=7)
    all_pairs = "sum(cents * (fixed + (area + x*gain)//bay)**2 for x in range(n))"
    # The third plan fits the first additional bay exactly.
    full = 7 * (2 * 3**2 + 3 * 4**2)

    rush = dict(n=7, fixed=2, gain=90, area=420, bay=450, cents=4, step=1)
    others = ("sum((cents + step*x) * (fixed + (gain*x + area)//bay) * "
              "(fixed + (area + (gain+1)*x - x)//bay - 1) for x in range(n))")
    # Excluding self-tests leaves 2, 6 and 12 ordered pairs in successive tiers.
    priority = 4 * 2 + (5 + 6 + 7 + 8 + 9) * 6 + 10 * 12

    loss = dict(n=6, fixed=6, area=100, loss=150, bay=500, cents=5)
    change = ("sum(cents * ((fixed + (area - loss*x)//bay)**2 - fixed**2) "
              "for x in range(n))")
    # A partial loss beyond the spare area closes a whole counter.
    credit = 5 * (6**2 + 4 * 5**2 + 4**2 - 6 * 6**2)

    return (
        ("Exact bay", all_pairs, plans, full),
        ("Other counters", others, rush, priority),
        ("Reduced hall", change, loss, credit),
        # A one-unit slope change hides behind identical floors on these plans.
        ("Different slopes", others.replace(" - x)", ")"), rush.copy(), None),
        ("Quadratic area", all_pairs.replace("x*gain", "x*x*gain"), plans.copy(), None),
        ("Variable power", all_pairs.replace("**2", "**power"), dict(plans, power=2), None),
    )
