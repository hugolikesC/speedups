"""Rank grain bowl recipes by how many whole portions the pantry can supply."""

from random import Random


# One bit per ingredient. Each group of six offers alternatives for one slot.
_PORTIONS = (
    ("rice", 75), ("bulgur", 70), ("noodles", 90), ("quinoa", 70),
    ("barley", 80), ("couscous", 65),
    ("beans", 120), ("tofu", 100), ("chickpeas", 110), ("lentils", 90),
    ("edamame", 85), ("cheese", 60),
    ("carrot", 70), ("spinach", 50), ("red_pepper", 90), ("cabbage", 75),
    ("cucumber", 80), ("corn", 60),
    ("tahini", 20), ("salsa", 45), ("yogurt", 40), ("pesto", 20),
    ("dressing", 25), ("hummus", 40),
)


def label():
    return "Pantry bowl recipe shortlist"


def k():
    return 8


def score(item, read):
    """Available hundredths of a portion, limited by the scarcest ingredient."""
    available = None
    while item:
        bit = item & -item
        field, grams = _PORTIONS[bit.bit_length() - 1]
        amount = 100 * read(field) // grams
        if not amount:
            return 0
        if available is None or amount < available:
            available = amount
        item ^= bit
    return available


def post(value):
    """The meal planner displays up to four complete portions."""
    return min(4, value // 100)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def sample(n, count):
        indices = list(range(n))
        return tuple(indices.pop(pick(len(indices))) for _ in range(count))

    def bowl(base):
        return ((1 << base) | (1 << (6 + pick(6))) |
                (1 << (12 + pick(6))) | (1 << (18 + pick(6))))

    # In a saved collection the featured grain is shared by most recipes.
    stock = [170 + pick(230) if i < 6 else unit * (1 + pick(5)) + pick(unit)
             for i, (_, unit) in enumerate(_PORTIONS)]
    initial = tuple((field, stock[i]) for i, (field, _) in enumerate(_PORTIONS))
    ordinary = []
    for base in sample(6, 4):
        recipes = tuple(bowl(base if pick(4) else pick(6)) for _ in range(144 + pick(49)))
        pins = tuple(recipes[i] for i in sample(len(recipes), 6))
        items = pins + recipes
        field = _PORTIONS[base][0]
        ordinary.append(((), items))

        # Preview setting aside three scoops for another dish, then cancel.
        scoop = 25 + pick(16)
        for count in (1, 2, 3):
            ordinary.append((((field, stock[base] - count * scoop),), items))
        ordinary.append((((field, stock[base]),), items))

        side = 12 + pick(12)
        stock[side] = max(0, stock[side] - 5 - pick(26))
        ordinary.append((((_PORTIONS[side][0], stock[side]),), items))
        stock[base] += 100 + pick(151)
        ordinary.append((((field, stock[base]),), items))
        ordinary.append(((), (recipes[pick(len(recipes))],) + items))

    # A smaller pantry is reconciled between successive discovery pages.
    # Each page presents a fresh mix of ingredients in a new order.
    def balance(unit):
        return pick(9 * unit // 2 + 1)

    small = tuple((field, balance(unit)) for field, unit in _PORTIONS)
    adverse = []
    for page in range(30):
        fields = sample(len(_PORTIONS), 4 + pick(6)) if page else ()
        changes = tuple((_PORTIONS[i][0], balance(_PORTIONS[i][1])) for i in fields)
        items = tuple(bowl(pick(6)) for _ in range(145 + pick(66)))
        adverse.append((changes, items))

    return {
        "ordinary": (initial, tuple(ordinary)),
        "adverse": (small, tuple(adverse)),
    }


def special(payload):
    """Project stock to shortage sets and retain short ordered threshold lists."""
    initial, frames = payload
    want = k()
    whole_page_prefix = tuple(range(want))
    slots = tuple(63 << start for start in range(0, 24, 6))
    fields = {name: (1 << i, unit) for i, (name, unit) in enumerate(_PORTIONS)}
    levels = {}
    bands = [0] * 5
    for field, amount in initial:
        bit, unit = fields[field]
        level = min(4, amount // unit)
        levels[field] = level
        bands[level] |= bit

    previous = ()
    cache = {}
    results = []
    for changes, items in frames:
        changed = False
        for field, amount in changes:
            bit, unit = fields[field]
            old = levels[field]
            new = min(4, amount // unit)
            if new != old:
                bands[old] ^= bit
                bands[new] |= bit
                levels[field] = new
                changed = True

        if items != previous:
            previous = items
            cache = {0: whole_page_prefix}
        elif not changed:
            results.append(results[-1])
            continue

        # At level t, forbidden ingredients are those with fewer than t portions.
        one = bands[0]
        two = one | bands[1]
        three = two | bands[2]
        four = three | bands[3]
        winners = []
        harder = -1
        for blocked in (four, three, two, one, 0):
            if blocked == harder:
                continue
            passing = cache.get(blocked)
            if passing is None:
                hits = []
                if not any(blocked & group == group for group in slots):
                    for pos, recipe in enumerate(items):
                        if not recipe & blocked:
                            hits.append(pos)
                            if len(hits) == want:
                                break
                passing = cache[blocked] = tuple(hits)

            # Earlier tiers already include every position passing a harder test.
            if not winners:
                winners.extend(passing)
            else:
                for pos in passing:
                    if items[pos] & harder:
                        winners.append(pos)
                        if len(winners) == want:
                            break
            if len(winners) == want:
                break
            harder = blocked
        results.append(tuple(winners))
    return tuple(results)
