"""Separate tile kits with one spacer at each crossing of row and column gaps."""


def cases():
    # 'first' counts initial row gaps and 'gaps' counts column gaps.
    # Including one spare makes the second kit exactly one pack.
    spare = dict(n=10, first=6, gaps=7, pack=50)
    one = "sum(pack*((gaps*(first+x)+pack)//pack)-gaps*(first+x)-1 for x in range(n))"
    unused = sum((-7*(6+x)-1) % 50 for x in range(10))

    # Shorter panels use a negative floor to round packet counts up.
    shorter = dict(n=8, first=10, gaps=8, pack=24)
    two = "sum(-pack*((-gaps*(first-x))//pack)-gaps*(first-x) for x in range(n))"
    left = sum((-8*rows) % 24 for rows in range(10, 2, -1))

    # Weight squared surplus by packet count. Both floors have the same
    # slope and intercept, even though only one numerator is factored.
    batch = dict(n=9, first=7, gaps=9, pack=50)
    surplus = "(pack*((gaps*(first+x)+pack-1)//pack)-gaps*(first+x))"
    count = "((x*gaps+first*gaps+pack-1)//pack)"
    three = f"sum({surplus}**2*{count} for x in range(n))"
    score = 0
    for rows in range(7, 16):
        packs, tail = divmod(rows*9, 50)
        if tail:
            score += (packs+1)*(50-tail)**2

    other = "((x*(gaps+1)+first*gaps+pack-1)//pack)"
    return (
        ("One spare", one, spare, unused),
        ("Shorter panels", two, shorter, left),
        ("Weighted surplus", three, batch, score),
        ("Different slopes", f"sum({surplus}**2*{other} for x in range(n))", batch.copy(), None),
        ("Named power", f"sum({surplus}**power*{count} for x in range(n))", dict(batch, power=2), None),
        ("Curved demand", "sum((gaps*(first+x)+x*x+pack-1)//pack for x in range(n))", batch.copy(), None),
    )
