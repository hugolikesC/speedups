"""Preview single-source replenishment for a retailer selling six-unit cases."""

from functools import cache
from random import Random


DEPOT = 1 << 48
LOCAL = 1 << 49


def label():
    return "Store replenishment by full cases"


def score(item):
    """Most units that one eligible source could send without overfilling."""
    need = (item & 255) - ((item >> 8) & 255)
    if need <= 0:
        return 0
    available = 0
    if item & DEPOT:
        free = ((item >> 16) & 255) - ((item >> 24) & 255)
        if free >= need:
            return need
        if free > 0:
            available = free
    if item & LOCAL:
        free = ((item >> 32) & 255) - ((item >> 40) & 255)
        if free >= need:
            return need
        if free > available:
            available = free
    return available


def post(value):
    """The pick list contains whole cases only."""
    return value // 6 if value > 0 else 0


def special(payload):
    _, frames = payload
    # Pair index x + 256*y gives the case count for x - y. Consecutive
    # x values for one y are a slice of the same one-dimensional table.
    scale = bytes(post(delta) for delta in range(-255, 256))
    cases_for_pair = b"".join(scale[255 - y:511 - y] for y in range(256))

    def allocate(item):
        limit = cases_for_pair[item & 65535]
        if not limit:
            return 0
        best = 0
        if item & DEPOT:
            best = cases_for_pair[(item >> 16) & 65535]
            if best >= limit:
                return limit
        if item & LOCAL:
            local = cases_for_pair[(item >> 32) & 65535]
            if local >= limit:
                return limit
            if local > best:
                return local
        return best

    # Two initial probes allow reuse across frames. Back off on one-off lines
    # while keeping the small pair table active on every frame.
    memo = cache(allocate)
    replies = []
    hits = pause = backoff = 0
    for _, items in frames:
        if pause:
            replies.append(tuple(map(allocate, items)))
            pause -= 1
            continue
        replies.append(tuple(map(memo, items)))
        total = memo.cache_info().hits
        if 8 * (total - hits) < len(items):
            pause = backoff
            backoff = min(8, 2 * backoff) if backoff else 1
        else:
            backoff = 0
        hits = total
    return tuple(replies)


def cases(seed):
    draw = Random(seed).random

    def below(n):
        return int(draw() * n)

    def bin_counts(promotion):
        stock = 36 + below(220)
        if promotion:
            held = stock - below(37)
        else:
            held = below(stock + 1)
        return stock, held

    def region(stores, promotion):
        # Sixteen varieties per shop. A local staging area serves up to three
        # shops. Both sources report stock and previously committed units.
        shelves = []
        for _ in range(stores * 16):
            target = 6 * (4 + below(17))
            on_hand = below(target // 2 + 1 if promotion else target + 19)
            shelves.append((target, on_hand))
        depot = [bin_counts(promotion) for _ in range(16)]
        local = [bin_counts(promotion) for _ in range(16 * ((stores + 2) // 3))]
        choices = (1, 2, 3, 3, 3) if promotion else (1, 1, 2, 3)
        routes = [choices[below(len(choices))] for _ in range(stores)]
        return shelves, depot, local, routes

    def snapshot(shelves, depot, local, routes):
        items = []
        for line, (target, on_hand) in enumerate(shelves):
            store, variety = divmod(line, 16)
            primary, reserved = depot[variety]
            nearby, pending = local[(store // 3) * 16 + variety]
            items.append(target | on_hand << 8 | primary << 16 | reserved << 24
                         | nearby << 32 | pending << 40 | routes[store] << 48)
        return (), tuple(items)

    shelves, depot, local, routes = region(12, False)
    ordinary = [snapshot(shelves, depot, local, routes)]
    for _ in range(27):
        # Sales and receipts, reservation revisions and a dispatch cutoff.
        for _ in range(10):
            i = below(len(shelves))
            target, units = shelves[i]
            change = 6 * (1 + below(3)) if below(5) == 0 else -1 - below(5)
            shelves[i] = target, max(0, min(255, units + change))
        for source in (depot, local):
            i = below(len(source))
            stock, held = source[i]
            held += (-12, -6, 6, 12)[below(4)]
            source[i] = stock, max(0, min(stock, held))
        routes[below(len(routes))] ^= 1 << below(2)
        ordinary.append(snapshot(shelves, depot, local, routes))

    # Each promotion wave covers a new region with tighter supply.
    adverse = tuple(snapshot(*region(8 + below(8), True)) for _ in range(28))
    return {"ordinary": ((), tuple(ordinary)), "adverse": ((), adverse)}
