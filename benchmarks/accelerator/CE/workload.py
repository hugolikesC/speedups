"""Preview whole trays of custom dessert cups from a shared pantry."""

from random import Random


# Each recipe specifies ready portions, the main stock and grams per cup,
# then the companion stock and grams per cup. One choice per layer.
_LAYERS = (
    (
        ("ready_oat", "oats_g", 25, "butter_g", 4),
        ("ready_biscuit", "biscuits_g", 22, "butter_g", 5),
        ("ready_wafer", "wafers_g", 18, "butter_g", 4),
        ("ready_cocoa", "cocoa_crumb_g", 24, "butter_g", 6),
        ("ready_ginger", "ginger_crumb_g", 22, "syrup_g", 4),
        ("ready_rice", "crisp_rice_g", 16, "syrup_g", 5),
        ("ready_granola", "granola_g", 24, "syrup_g", 3),
        ("ready_coconut", "coconut_g", 18, "syrup_g", 4),
    ),
    (
        ("ready_vanilla", "vanilla_mix_g", 7, "cream_g", 38),
        ("ready_mocha", "mocha_mix_g", 9, "cream_g", 36),
        ("ready_lemon", "lemon_curd_g", 16, "cream_g", 30),
        ("ready_caramel", "caramel_g", 12, "cream_g", 34),
        ("ready_honey", "honey_g", 8, "yogurt_g", 40),
        ("ready_maple", "maple_g", 9, "yogurt_g", 42),
        ("ready_rose", "rose_mix_g", 5, "yogurt_g", 44),
        ("ready_mint", "mint_mix_g", 6, "yogurt_g", 42),
    ),
    (
        ("ready_berry", "berries_g", 30, "glaze_g", 6),
        ("ready_cherry", "cherries_g", 28, "glaze_g", 5),
        ("ready_peach", "peaches_g", 33, "glaze_g", 7),
        ("ready_mango", "mango_g", 32, "glaze_g", 6),
        ("ready_pear", "pears_g", 32, "spice_mix_g", 2),
        ("ready_apple", "apples_g", 30, "spice_mix_g", 3),
        ("ready_plum", "plums_g", 26, "spice_mix_g", 2),
        ("ready_fig", "figs_g", 25, "spice_mix_g", 2),
    ),
    (
        ("ready_almond", "almonds_g", 9, "dark_drizzle_g", 5),
        ("ready_pecan", "pecans_g", 8, "dark_drizzle_g", 6),
        ("ready_pretzel", "pretzel_bits_g", 7, "dark_drizzle_g", 4),
        ("ready_chips", "toffee_chips_g", 6, "dark_drizzle_g", 4),
        ("ready_crunch", "sugar_crunch_g", 6, "white_drizzle_g", 4),
        ("ready_cashew", "cashews_g", 8, "white_drizzle_g", 5),
        ("ready_pistachio", "pistachios_g", 7, "white_drizzle_g", 6),
        ("ready_citrus", "candied_peel_g", 6, "white_drizzle_g", 4),
    ),
)


def label():
    return "Dessert cup tray planner"


def _fresh(recipe, read):
    _, main, grams, companion, extra = recipe
    portions = read(main) // grams
    if portions <= 0:
        return 0
    return max(0, min(portions, read(companion) // extra))


def score(item, read):
    cups = ((item >> 12) + 1) * 6
    for layer in _LAYERS:
        recipe = layer[item & 7]
        ready = max(0, read(recipe[0]))
        if ready < cups:
            cups = min(cups, ready + _fresh(recipe, read))
            if not cups:
                break
        item >>= 3
    return cups


def post(value):
    return value // 6


def _pair(capacities, offset, limits):
    # A row for each upper choice, indexed by the lower choice.
    first = capacities[offset:offset + 8]
    return b"".join(first.translate(limits[n]) for n in capacities[offset + 8:offset + 16])


def special(payload):
    initial, frames = payload
    stock = {key: max(0, value) for key, value in initial}
    recipes = tuple(recipe for layer in _LAYERS for recipe in layer)
    affected = {}
    for i, (ready, main, _, companion, _) in enumerate(recipes):
        affected[ready] = affected[main] = 1 << i
        affected[companion] = affected.get(companion, 0) | (1 << i)

    # limits[t][x] is min(t, x). At most 16 trays can be requested.
    identity = bytes(range(256))
    limits = tuple(identity[:t] + bytes([t]) * (256 - t) for t in range(17))
    capacities = bytearray([255]) * len(recipes)
    dirty = (1 << len(recipes)) - 1
    answers = []
    for changes, items in frames:
        for name, quantity in changes:
            if quantity < 0:
                quantity = 0
            if quantity != stock[name]:
                stock[name] = quantity
                dirty |= affected.get(name, 0)

        # Finish the batch before checking any capacity. Multiple changed
        # fields in the same recipe require just one fresh calculation.
        rebuild = 0
        while dirty:
            bit = dirty & -dirty
            dirty -= bit
            i = bit.bit_length() - 1
            ready, main, grams, companion, extra = recipes[i]
            if stock[ready] >= 96:
                trays = 16
            else:
                fresh = min(stock[main] // grams, stock[companion] // extra)
                trays = min(16, (stock[ready] + fresh) // 6)
            if trays != capacities[i]:
                capacities[i] = trays
                rebuild |= 1 << (i // 16)

        if rebuild & 1:
            lower = _pair(capacities, 0, limits)
        if rebuild & 2:
            upper_pair = _pair(capacities, 16, limits)
            upper = b"".join(upper_pair.translate(limit) for limit in limits[1:])

        result = []
        append = result.append
        for item in items:
            a = lower[item & 63]
            b = upper[item >> 6]
            append(a if a < b else b)
        answers.append(tuple(result))
    return tuple(answers)


def _draw(rng, n):
    return int(rng.random() * n)


def _pantry():
    # Storage ranges in prepared portions and grams.
    fields = []
    for layer in _LAYERS:
        for ready, main, grams, _, _ in layer:
            fields.extend(((ready, 36), (main, 96 * grams)))
    fields.extend((("butter_g", 560), ("syrup_g", 450),
                   ("cream_g", 3850), ("yogurt_g", 4100),
                   ("glaze_g", 650), ("spice_mix_g", 240),
                   ("dark_drizzle_g", 540), ("white_drizzle_g", 480)))
    return fields


def _menu(rng, adverse, previous):
    # A collection fixes the base and the requested number of trays.
    items = []
    if previous and not adverse:
        items.extend(previous[:6])
    for _ in range(16 + _draw(rng, 5)):
        trays = 8 + _draw(rng, 9) if adverse else 1 + _draw(rng, 16)
        base = _draw(rng, 8)
        for _ in range(8 + _draw(rng, 5)):
            filling = _draw(rng, 8)
            fruit = _draw(rng, 8)
            finish = _draw(rng, 8)
            items.append(((trays - 1) << 12) | (finish << 9) |
                         (fruit << 6) | (filling << 3) | base)
    return tuple(items)


def _stream(rng, adverse):
    fields = _pantry()
    initial = tuple((name, _draw(rng, maximum + 1)) for name, maximum in fields)
    stock = dict(initial)
    frames = []
    previous = ()
    for number in range(24):
        changes = []
        if number and (adverse or number % 5):
            pool = fields.copy()
            count = 36 + _draw(rng, 25) if adverse else 1 + _draw(rng, 6)
            for _ in range(count):
                name, maximum = pool.pop(_draw(rng, len(pool)))
                if adverse:
                    quantity = _draw(rng, maximum + 1)
                else:
                    delta = 1 + _draw(rng, maximum // 4)
                    if _draw(rng, 3):
                        quantity = max(0, stock[name] - delta)
                    else:
                        quantity = min(maximum, stock[name] + delta)
                stock[name] = quantity
                changes.append((name, quantity))
        previous = _menu(rng, adverse, previous)
        frames.append((tuple(changes), previous))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _stream(rng, False), "adverse": _stream(rng, True)}
