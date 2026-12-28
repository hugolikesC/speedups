"""Stock badges for a pottery studio's retail and wholesale displays."""

from operator import itemgetter
from random import Random


_GLAZES = ("ash", "ink", "sand", "jade", "mist", "honey", "cloud", "slate")
_FORMS = ("cup", "saucer", "mug", "plate", "side", "bowl", "beaker")
_OFFERS = (
    ("cup",), ("saucer",), ("mug",), ("plate",), ("side",), ("bowl",), ("beaker",),
    ("cup", "saucer"), ("mug", "side"), ("mug", "bowl"), ("plate", "beaker"),
    ("plate", "side", "bowl"), ("side", "bowl"), ("cup", "saucer", "side"),
    ("plate", "side", "bowl", "beaker"), ("plate", "side", "bowl", "cup", "saucer"),
)
_PACKS = (1, 2, 4, 6)


def label():
    return "Pottery stock badges for matching tableware"


def score(item, read):
    """Number of complete packs available after reserving outstanding orders."""
    glaze, option = divmod(item, 64)
    offer, size = divmod(option, 4)
    quantity = _PACKS[size]
    prefix = _GLAZES[glaze] + "_"
    limiting = None
    for form in _OFFERS[offer]:
        key = prefix + form
        ready = read(key)
        if ready < quantity:
            return 0
        held = read(key + "_held")
        free = ready - held if held > 0 else ready
        if free < quantity:
            return 0
        if limiting is None or free < limiting:
            limiting = free
    return limiting // quantity


def post(value):
    """Unavailable, last pack, two or three packs, or at least four."""
    if value < 1:
        return 0
    if value == 1:
        return 1
    if value < 4:
        return 2
    return 3


def _display(forms):
    """Each form carries the four badges in pack order, monotone in free stock."""
    cup, saucer, mug, plate, side, bowl, beaker = forms
    tea = min(cup, saucer)
    soup = min(side, bowl)
    dinner = min(plate, soup)
    return [*cup, *saucer, *mug, *plate, *side, *bowl, *beaker,
            *tea, *min(mug, side), *min(mug, bowl), *min(plate, beaker),
            *dinner, *soup, *min(tea, side), *min(dinner, beaker), *min(dinner, tea)]


def special(payload):
    initial, frames = payload
    stock = dict(initial)
    keys = []
    index = {}
    for glaze in _GLAZES:
        for form in _FORMS:
            ready = glaze + "_" + form
            held = ready + "_held"
            index[ready] = index[held] = len(keys)
            keys.append((ready, held))

    # All four badges saturate with four of the largest pack.
    cap = 4 * max(_PACKS)
    bands = [tuple(post(n // size) for size in _PACKS) for n in range(cap + 1)]
    forms = [None] * len(keys)
    catalogue = [0] * (len(_GLAZES) * 64)
    replies = []
    for changes, items in frames:
        stock.update(changes)
        if not replies or len(changes) >= len(keys):
            inspect = range(len(keys))
        else:
            inspect = {index[field] for field, _ in changes}
        dirty = set()
        for i in inspect:
            ready, held = keys[i]
            count = stock[ready]
            booked = stock[held]
            if count > 0 and booked > 0:
                count -= booked
            if count <= 0:
                vector = bands[0]
            elif count >= cap:
                vector = bands[-1]
            else:
                vector = bands[count]
            if vector != forms[i]:
                forms[i] = vector
                dirty.add(i // 7)
        for glaze in dirty:
            start = 7 * glaze
            offset = 64 * glaze
            catalogue[offset:offset + 64] = _display(forms[start:start + 7])
        # Each request contains at least eight positions, including repeats.
        replies.append(itemgetter(*items)(catalogue))
    return tuple(replies)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def sample(values, n):
        pool = list(values)
        return tuple(pool.pop(pick(len(pool))) for _ in range(n))

    def inventory(recount):
        counts = {}
        for glaze in _GLAZES:
            for form in _FORMS:
                key = glaze + "_" + form
                counts[key] = 3 + pick(21) if recount else 9 + pick(22)
                counts[key + "_held"] = pick(10) if recount else pick(9)
        return counts

    def panel(glazes, offers, sizes):
        return [g * 64 + offer * 4 + size
                for g in glazes for offer in offers for size in sizes]

    def with_quotes(items):
        quotes = tuple(items[pick(len(items))] for _ in range(8 + pick(9)))
        return tuple(items) + quotes

    def transaction(counts, glaze):
        prefix = _GLAZES[glaze] + "_"
        action = pick(8)
        if action < 4:
            # Reservations can exceed ready stock while a firing is pending.
            offer = _OFFERS[pick(len(_OFFERS))]
            amount = _PACKS[pick(len(_PACKS))]
            names = (prefix + form + "_held" for form in offer)
            return tuple((key, counts[key] + amount) for key in names)
        if action < 7:
            held = [prefix + form for form in _FORMS
                    if counts[prefix + form + "_held"] > 0]
            if held:
                key = held[pick(len(held))]
                booked = key + "_held"
                amount = min(counts[booked], 1 + pick(4))
                if action == 6:
                    return ((booked, counts[booked] - amount),)
                if counts[key] > 0:
                    shipped = min(amount, counts[key])
                    return ((key, counts[key] - shipped), (booked, counts[booked] - shipped))
        key = prefix + _FORMS[pick(len(_FORMS))]
        return ((key, counts[key] + 3 + pick(8)),)

    def shop_day():
        counts = inventory(False)
        initial = tuple(counts.items())
        popularity = sample(range(8), 8)
        frames = []
        for step in range(36):
            # The two most requested glazes account for most order changes.
            roll = pick(10)
            if roll < 7:
                active = popularity[:2]
            elif roll < 9:
                active = popularity[2:4]
            else:
                active = popularity[4:]
            changes = () if step % 9 == 0 else transaction(counts, active[pick(len(active))])
            counts.update(changes)
            featured = popularity[pick(3)]
            items = panel((featured,), range(16), range(4))
            items += panel(popularity[:4 + pick(2)], (0, 2, 7, 8, 9, 13), (0, 1))
            dinner = popularity[:2] + sample(popularity[2:], 2)
            items += panel(dinner, (10, 11, 12, 14, 15), (1, 2, 3))
            frames.append((changes, with_quotes(items)))
        return initial, tuple(frames)

    def market_recounts():
        counts = inventory(True)
        initial = tuple(counts.items())
        frames = []
        for _ in range(24):
            # Whole glaze lines submit reconciled shelf and reservation counts.
            edits = []
            for glaze in sample(_GLAZES, 5 + pick(4)):
                for form in _FORMS:
                    key = glaze + "_" + form
                    held = key + "_held"
                    ready_now = min(36, max(0, counts[key] + pick(15) - 7))
                    held_now = min(16, max(0, counts[held] + pick(11) - 5))
                    edits.extend(((key, ready_now), (held, held_now)))
            counts.update(edits)
            order = sample(range(8), 8)
            items = panel(order, sample(range(7, 16), 7 + pick(3)), (1, 2, 3))
            items += panel(order, sample(range(9), 5 + pick(2)), (0, 1))
            frames.append((tuple(edits), with_quotes(items)))
        return initial, tuple(frames)

    return {"ordinary": shop_day(), "adverse": market_recounts()}
