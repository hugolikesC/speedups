"""Find compatible paint recipes for saved hobby projects and new samples."""

from collections import defaultdict
from math import isqrt
from random import Random


_SHOWN = 8


def label():
    return "Hobby store paint matching"


def k():
    return _SHOWN


def score(item, read):
    """Return a weighted squared RGB error, or -1 for an unavailable batch."""
    base = item >> 24
    jars = read("jars")
    if read(f"stock_{base}") < jars:
        return -1
    if read(f"price_{base}") * jars > read("budget"):
        return -1
    target = read("shade")
    r = ((item >> 16) & 255) - (target >> 16)
    g = ((item >> 8) & 255) - ((target >> 8) & 255)
    b = (item & 255) - (target & 255)
    return 3 * r * r + 6 * g * g + b * b


def post(value):
    """Higher grades are preferable. Grade zero is reserved for exclusions."""
    return 0 if value < 0 else 256 - isqrt(value // 10)


class _Palette:
    """Defer each base's color work until the base is first available."""

    __slots__ = ("pending", "unseen", "ordered", "watch", "last", "answer")

    def __init__(self, items):
        pending = defaultdict(list)
        for pos, item in enumerate(items):
            pending[1 << (item >> 24)].append(pos)
        self.pending = pending
        self.unseen = sum(pending)  # distinct one-bit keys
        self.ordered = []
        self.watch = self.last = 0
        self.answer = None

    def pick(self, items, shade, allowed):
        fresh = self.unseen & allowed
        if self.answer is not None and not fresh and not (self.watch & (allowed ^ self.last)):
            return self.answer

        n = len(items)
        ordered = self.ordered
        if fresh:
            self.unseen ^= fresh
            red, green, blue = shade >> 16, (shade >> 8) & 255, shade & 255
            while fresh:
                bit = fresh & -fresh
                fresh ^= bit
                for pos in self.pending.pop(bit):
                    item = items[pos]
                    r = ((item >> 16) & 255) - red
                    g = ((item >> 8) & 255) - green
                    b = (item & 255) - blue
                    error = 3 * r * r + 6 * g * g + b * b
                    # The displayed grade, including its rounding, sets ties.
                    ordered.append(isqrt(error // 10) * n + pos)
            ordered.sort()

        picked = []
        watch = 0
        for key in ordered:
            pos = key % n
            bit = 1 << (items[pos] >> 24)
            watch |= bit
            if bit & allowed:
                picked.append(pos)
                if len(picked) == _SHOWN:
                    break
        if len(picked) < _SHOWN:
            # All eligible positions are already included. Take the earliest
            # remaining positions, which are tied at grade zero.
            for pos in range(_SHOWN):
                if not (allowed & (1 << (items[pos] >> 24))):
                    picked.append(pos)
                    if len(picked) == _SHOWN:
                        break
        self.watch, self.last = watch, allowed
        self.answer = tuple(picked)
        return self.answer


def special(payload):
    initial, frames = payload
    fields = dict(initial)
    bases = [(1 << int(name[6:]), name, "price_" + name[6:])
             for name, _ in initial if name.startswith("stock_")]
    palettes = {}
    replies = []
    for changes, items in frames:
        fields.update(changes)
        jars, budget = fields["jars"], fields["budget"]
        allowed = 0
        for bit, stock, price in bases:
            if fields[stock] >= jars and fields[price] * jars <= budget:
                allowed |= bit
        if not allowed:
            replies.append(tuple(range(_SHOWN)))
            continue
        key = fields["shade"], items
        palette = palettes.get(key)
        if palette is None:
            palette = palettes[key] = _Palette(items)
        replies.append(palette.pick(items, key[0], allowed))
    return tuple(replies)


def _sample(rng, center, spread):
    r, g, b = (channel + rng.randint(-spread, spread) for channel in center)
    return (r << 16) | (g << 8) | b


def _book(rng):
    center = tuple(rng.randint(40, 215) for _ in range(3))
    rows = []
    for base in rng.sample(range(12), rng.randint(7, 10)):
        for _ in range(rng.randint(16, 23)):
            rows.append((base << 24) | _sample(rng, center, 36))
    # The same recipe can appear in a supplier list and a favorites list.
    rows.extend(rng.sample(rows, 6))
    rng.shuffle(rows)
    jars = rng.randint(1, 5)
    return center, _sample(rng, center, 21), jars, jars * rng.randint(650, 1200), rows


def _job(seed, changing):
    rng = Random(seed)
    books = [_book(rng) for _ in range(6)]
    _, shade, jars, budget, _ = books[0]
    fields = {"shade": shade, "jars": jars, "budget": budget}
    for base in range(12):
        fields[f"stock_{base}"] = rng.randint(0, 12)
        fields[f"price_{base}"] = 25 * rng.randint(16, 50)
    initial = tuple(fields.items())
    frames = []
    order = list(range(len(books)))
    for lap in range(5):
        if lap:
            rng.shuffle(order)
        for project in order:
            center, shade, jars, budget, rows = books[project]
            if changing:
                # A new sample and a newly assembled selection at the counter.
                shade = _sample(rng, center, 33)
                jars = rng.randint(1, 7)
                budget = jars * rng.randint(525, 1250)
                rows = rng.sample(rows, len(rows) - rng.randint(0, 32))
            replacements = {"shade": shade, "jars": jars, "budget": budget}
            if frames:
                for base in rng.sample(range(12), rng.randint(1, 3)):
                    key = f"stock_{base}"
                    replacements[key] = max(0, fields[key] + rng.choice((-2, -1, 1, 3)))
                if rng.randrange(5) == 0:
                    key = f"price_{rng.randrange(12)}"
                    replacements[key] = max(100, fields[key] + rng.choice((-50, 25, 50)))
            changes = tuple((name, value) for name, value in replacements.items()
                            if fields[name] != value)
            fields.update(changes)
            frames.append((changes, tuple(rows)))
    return initial, tuple(frames)


def cases(seed):
    return {"ordinary": _job(seed, False), "adverse": _job(seed, True)}
