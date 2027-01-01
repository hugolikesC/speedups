"""Quote a trial run of bird feed blends for a wildlife centre.

Each pouch starts with one 25 g scoop each of oats and sunflower hearts.
The indices x and y count extra scoops of oats and hearts respectively.
Fill limits are in scoops. The ingredient budget excludes the pouch.
Return the total in cents to pack one pouch of every qualifying blend.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    oats = rng.randint(3, 6)
    hearts = rng.randint(9, 15)
    pouch = rng.randint(4, 10)

    # Use the middle recipe to set the target fill and ingredient budget.
    oatcount = max(1, (n + 1) // 2)
    heartcount = max(1, (h + 1) // 2)
    target = oatcount + heartcount
    margin = target // 5
    params = {
        "n": n, "h": h, "oats": oats, "hearts": hearts, "pouch": pouch,
        "low": target - margin, "high": target + margin,
        "budget": oatcount * oats + heartcount * hearts,
    }
    source = (
        "sum(pouch + oats * (x + 1) + hearts * (y + 1) "
        "for x in range(n) for y in range(h) "
        "if x + y + 2 >= low and x + y + 2 <= high "
        "and oats * (x + 1) + hearts * (y + 1) <= budget)"
    )
    return source, params


def direct(params):
    total = 0
    for oat_scoops in range(1, params["n"] + 1):
        for heart_scoops in range(1, params["h"] + 1):
            fill = oat_scoops + heart_scoops
            if fill < params["low"] or fill > params["high"]:
                continue
            ingredients = oat_scoops * params["oats"] + heart_scoops * params["hearts"]
            if ingredients <= params["budget"]:
                total += ingredients + params["pouch"]
    return total
