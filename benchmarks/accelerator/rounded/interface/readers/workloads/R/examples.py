"""Cut progressively longer ribbon rolls into retail spools.

Lengths are in metres. Each roll is cut separately. The shop can rewind
the offcut or keep it on a partly filled spool for sample orders.
"""

from random import Random


def examples(seed):
    rng = Random(seed)
    spool = rng.choice((10, 20, 30, 40))
    start = rng.randint(90, 190)
    rolls = dict(n=rng.randint(8, 256), start=start, gain=rng.randint(1, 4), spool=spool)
    target = start // spool + rng.randint(1, 6)
    return (
        (
            "Full retail spools",
            "sum((start + gain*x)//spool for x in range(n))",
            rolls.copy(),
        ),
        (
            "Offcut metres",
            "sum(start + gain*x - spool*((start + gain*x)//spool) for x in range(n))",
            rolls.copy(),
        ),
        (
            "Sleeve and separator cost in cents",
            # All rolls yield at least two spools. Each gap needs a separator.
            "sum(sleeve*((start + gain*x)//spool) + "
            "divider*(((x*gain + start)//spool) - 1) for x in range(n))",
            dict(rolls, sleeve=rng.randint(8, 17), divider=rng.randint(2, 5)),
        ),
        (
            "Tagging and rewinding seconds",
            # Tag counts use centimetres. Rewinding is charged per metre.
            "sum(tag*((100*(start+x*gain))//(100*spool)) + "
            "rewind*(start+gain*x - spool*((start+gain*x)//spool)) for x in range(n))",
            dict(rolls, tag=rng.randint(6, 12), rewind=rng.randint(1, 4)),
        ),
        (
            "Squared deviation from the spool target",
            "sum( (target - (start + x * gain) // spool) ** 2 for x in range(n) )",
            dict(rolls, target=target),
        ),
        (
            "Weighted squared unused capacity",
            # Round up for sample spools. Give later, longer rolls more weight.
            "sum((x+1) * (spool * -((-start - gain*x)//spool) "
            "- (start + gain*x))**2 for x in range(n))",
            rolls.copy(),
        ),
        (
            "Two matching rolls cut to different sizes",
            "sum((start+gain*x)//spool + (start+gain*x)//short for x in range(n))",
            dict(rolls, short=spool // 2),
        ),
        (
            "Fourth power penalty for missed spool targets",
            "sum((((start+gain*x)//spool) - target)**2 "
            "* (target - ((gain*x+start)//spool))**2 for x in range(n))",
            dict(rolls, target=target),
        ),
    )
