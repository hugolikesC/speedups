"""Dispatch badges for a clothing catalogue with stock and made-to-order sizes."""

from operator import itemgetter
from random import Random


def label():
    return "Clothing catalogue dispatch days"


def score(item, read):
    """Working minutes to dispatch, or -1 for an unavailable variant."""
    family, size = divmod(item, 8)
    if read(f"stock_{family}") & (1 << size):
        return read("packing")
    if not read("orders"):
        return -1
    cloth = read(f"fabric_{family % 8}")
    if cloth < 0:
        return -1
    line = read(f"line_{family // 16}")
    if line < 0:
        return -1
    return max(cloth, line) + read(f"work_{family // 8}") + read("packing")


def post(value):
    """Zero means unavailable. Day seven includes all later dispatches."""
    return 0 if value < 0 else min(7, (value + 479) // 480)


def special(payload):
    """Collect field changes by family and expand at most two badges per family."""
    initial, frames = payload
    stock = [0] * 96
    cloth = [0] * 8
    lines = [0] * 6
    work = [0] * 12
    shop = [0, 0]
    full = (1 << 96) - 1
    bindings = {"orders": (shop, 0, full), "packing": (shop, 1, full)}
    for f in range(96):
        bindings[f"stock_{f}"] = stock, f, 1 << f
    # The geometric sum has a bit at the start of every group of eight.
    stripe = full // 255
    for c in range(8):
        bindings[f"fabric_{c}"] = cloth, c, stripe << c
    for line in range(6):
        bindings[f"line_{line}"] = lines, line, 65535 << (16 * line)
    for style in range(12):
        bindings[f"work_{style}"] = work, style, 255 << (8 * style)
    for field, value in initial:
        table, index, _ = bindings[field]
        table[index] = value

    badges = [0] * 768
    signatures = [None] * 96
    answers = []
    dirty = full
    for changes, items in frames:
        for field, value in changes:
            table, index, impact = bindings[field]
            if table[index] != value:
                table[index] = value
                dirty |= impact
        if dirty:
            orders, packing = shop
            ready = post(packing)
            while dirty:
                f = dirty.bit_length() - 1
                dirty ^= 1 << f
                mask = stock[f]
                made = 0
                if mask != 255 and orders:
                    supply, start = cloth[f % 8], lines[f // 16]
                    if supply >= 0 and start >= 0:
                        made = post(max(supply, start) + work[f // 8] + packing)

                # Canonicalize uniform blocks locally. Keep the real stock intact.
                if mask == 255 or ready == made:
                    mask, made = 0, ready
                signature = mask, ready if mask else 0, made
                if signature == signatures[f]:
                    continue
                signatures[f] = signature
                offset = 8 * f
                if mask:
                    badges[offset:offset + 8] = (
                        ready if mask & 1 else made, ready if mask & 2 else made,
                        ready if mask & 4 else made, ready if mask & 8 else made,
                        ready if mask & 16 else made, ready if mask & 32 else made,
                        ready if mask & 64 else made, ready if mask & 128 else made,
                    )
                else:
                    badges[offset:offset + 8] = (made,) * 8
        # Every request has at least eight positions, so this yields a tuple.
        answers.append(itemgetter(*items)(badges))
    return tuple(answers)


def _catalogue(rng, promotion):
    """Two size selections per swatch plus a strip of featured variants."""
    def restock():
        return rng.choice((-1, 0, 0, 0, 240, 480, 960, 1440, 3360))

    def inventory():
        chance = rng.choice((0, 20, 40, 65, 80, 100))
        return sum(1 << i for i in range(8) if rng.randrange(100) < chance)

    state = {f"stock_{f}": inventory() for f in range(96)}
    state.update((f"fabric_{c}", restock()) for c in range(8))
    state.update((f"line_{j}", 30 * rng.randrange(32)) for j in range(6))
    state.update((f"work_{s}", 15 * rng.randint(2, 18)) for s in range(12))
    state.update(orders=1, packing=15 * rng.randint(2, 12))
    initial = tuple(state.items())

    grid = []
    for style in range(12):
        sizes = rng.sample(range(1, 7), 2)
        for colour in range(8):
            base = 64 * style + 8 * colour
            grid.extend(base + size for size in sizes)
    featured = rng.sample(range(len(grid)), 8)
    frames = []
    for frame in range(28):
        changes = {}
        if frame:
            if promotion:
                # Bulk warehouse sync and new estimates from production.
                for f in rng.sample(range(96), rng.randint(24, 48)):
                    changes[f"stock_{f}"] = inventory()
                for c in rng.sample(range(8), 3):
                    changes[f"fabric_{c}"] = restock()
                for j in rng.sample(range(6), 2):
                    changes[f"line_{j}"] = rng.choice((-1, 0, 360, 720, 2400))
                changes["packing"] = 30 * rng.randint(9, 24)
                if frame in (8, 11, 19, 21):
                    changes["orders"] = 1 - state["orders"]
            elif frame % 9:
                # A few sales, returns and occasional revised estimates.
                for f in rng.sample(range(96), rng.randint(1, 5)):
                    key = f"stock_{f}"
                    changes[key] = state[key] ^ (1 << rng.randrange(8))
                if frame % 4 == 0:
                    changes[f"fabric_{rng.randrange(8)}"] = restock()
                if frame % 5 == 0:
                    changes[f"line_{rng.randrange(6)}"] = 30 * rng.randrange(40)
                if frame % 7 == 0:
                    changes[f"work_{rng.randrange(12)}"] = 15 * rng.randint(2, 18)
                if frame % 12 == 0:
                    changes["packing"] = 15 * rng.randint(2, 12)
            state.update(changes)
            count = rng.randint(30, 60) if promotion else rng.randint(1, 6)
            for pos in rng.sample(range(len(grid)), count):
                family, size = divmod(grid[pos], 8)
                grid[pos] = family * 8 + (size + rng.randint(1, 7)) % 8
            if frame % (2 if promotion else 7) == 0:
                featured = rng.sample(range(len(grid)), rng.randint(4, 12))
        items = tuple(grid) + tuple(grid[i] for i in featured)
        frames.append((tuple(changes.items()), items))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _catalogue(rng, False), "adverse": _catalogue(rng, True)}
