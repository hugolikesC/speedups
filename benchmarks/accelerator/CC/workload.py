"""Rank freight transfer options as the local timetable is revised."""

from itertools import repeat
from random import Random


def label():
    return "Freight transfer platforms"


def k():
    return 8


def score(item, read):
    # One five-minute start tick, then 5, 4 and 5 bits for the three IDs.
    start = 5 * (item >> 14)
    arrival = read(f"eta_{(item >> 9) & 31}")
    if arrival < 0:
        return -1
    staging = start - arrival - 5
    if staging < 0:
        return staging
    free = read(f"free_{(item >> 5) & 15}")
    if free < 0:
        return -1
    platform = start - free
    if platform < 0:
        return platform
    cutoff = read(f"cut_{item & 31}")
    if cutoff < 0:
        return -1
    return min(staging, platform, cutoff - start - 15)


def post(value):
    if value < 0:
        return 0
    return min(5, 1 + value // 5)


def _write(ticks, field, value):
    # Push rounding to timetable updates. A release needs a ceiling, a
    # deadline needs a floor. An unavailable resource cannot meet any slot.
    name, number = field.split("_")
    index = int(number)
    if name == "eta":
        ticks[index] = 288 if value < 0 else (value + 9) // 5
    elif name == "free":
        ticks[32 + index] = 288 if value < 0 else (value + 4) // 5
    else:
        ticks[48 + index] = (value - 15) // 5


def _tier(item, ticks):
    start = item >> 14
    arrival = ticks[(item >> 9) & 31]
    free = ticks[32 + ((item >> 5) & 15)]
    lead = start - (arrival if arrival > free else free)
    if lead < 0:
        return 0
    spare = ticks[48 + (item & 31)] - start
    if spare < lead:
        lead = spare
    return 0 if lead < 0 else 5 if lead >= 4 else lead + 1


def _winners(tiers):
    # Within a band, forward search already yields the required tie order.
    answer = []
    limit = k()
    for band in range(5, -1, -1):
        pos = tiers.find(band)
        while pos >= 0:
            answer.append(pos)
            if len(answer) == limit:
                return tuple(answer)
            pos = tiers.find(band, pos + 1)
    return tuple(answer)


class _Manifest:
    def __init__(self, items, ticks):
        self.items = items
        self.previous = ticks.copy()
        self.tiers = bytearray(map(_tier, items, repeat(ticks)))
        self.answer = _winners(self.tiers)
        self.links = None

    def refresh(self, ticks):
        previous = self.previous
        if previous == ticks:
            return self.answer
        # Build reverse links only on a revisit with a different timetable.
        if self.links is None:
            links = {}
            for pos, item in enumerate(self.items):
                links.setdefault((item >> 9) & 31, []).append(pos)
                links.setdefault(32 + ((item >> 5) & 15), []).append(pos)
                links.setdefault(48 + (item & 31), []).append(pos)
            self.links = links

        changed = []
        for field, positions in self.links.items():
            if ticks[field] != previous[field]:
                changed.extend(positions)
        self.previous = ticks.copy()
        if not changed:
            return self.answer

        tiers = self.tiers
        last = self.answer[-1]
        cutoff = tiers[last]
        dirty = False
        # A position can occur at most three times. Each evaluation sees
        # the whole new frame, so a second visit cannot change its tier.
        if len(changed) >= len(tiers):
            changed = range(len(tiers))
        for pos in changed:
            old = tiers[pos]
            new = _tier(self.items[pos], ticks)
            if old != new:
                tiers[pos] = new
                better = old if old > new else new
                if better > cutoff or (better == cutoff and pos <= last):
                    dirty = True
        if dirty:
            self.answer = _winners(tiers)
        return self.answer


def special(payload):
    initial, frames = payload
    ticks = [0] * 80
    for field, value in initial:
        _write(ticks, field, value)
    manifests = {}
    answers = []
    for changes, items in frames:
        for field, value in changes:
            _write(ticks, field, value)
        page = manifests.get(items)
        if page is None:
            page = manifests[items] = _Manifest(items, ticks)
            answers.append(page.answer)
        else:
            answers.append(page.refresh(ticks))
    return tuple(answers)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def choose(values, n):
        pool = list(values)
        for i in range(n):
            j = i + draw(len(pool) - i)
            pool[i], pool[j] = pool[j], pool[i]
        return pool[:n]

    def build(disrupted):
        # Four transfer waves, each with six incoming and outgoing services.
        slots = (99, 102, 105, 108)
        base = {}
        for wave, tick in enumerate(slots):
            for j in range(6):
                code = 6 * wave + j
                base[f"eta_{code}"] = tick * 5 - 33 + 5 * j + draw(8)
                base[f"cut_{code}"] = tick * 5 + 12 + 5 * j + draw(10)
            for j in range(3):
                base[f"free_{3 * wave + j}"] = tick * 5 - 29 + 7 * j + draw(10)

        def manifest(wave):
            services = range(6 * wave, 6 * wave + 6)
            bays = [(3 * wave + j) % 12 for j in range(5)]
            items = []
            for incoming in choose(services, 6):
                for outgoing in choose(services, 3 + draw(3)):
                    tick = slots[wave] + (draw(5) - 2 if disrupted else 0)
                    for bay in bays:
                        item = (tick << 14) | (incoming << 9) | (bay << 5) | outgoing
                        items.append(item)
                        if draw(8) == 0:
                            items.append(item)  # another consignment on this route
            return tuple(items)

        routine = [manifest(wave) for wave in range(4)] if not disrupted else None
        fields = tuple(base)
        frames = []
        for cycle in range(8):
            for wave in choose(range(4), 4):
                if disrupted:
                    changes = []
                    for name in choose(fields, 10 + draw(11)):
                        forecast = base[name] + draw(35) - 9
                        if name.startswith("free_") and draw(6) == 0:
                            forecast = -1
                        changes.append((name, forecast))
                    items = manifest(wave)
                else:
                    changes = []
                    if frames and draw(5):
                        train = 6 * wave + draw(6)
                        name = ("eta_" if draw(2) else "cut_") + str(train)
                        changes.append((name, base[name] + draw(17) - 5))
                    if cycle in (2, 3, 6):
                        bay = f"free_{3 * wave + 1}"
                        changes.append((bay, -1 if cycle == 2 else base[bay] + draw(12)))
                    items = routine[wave]
                frames.append((tuple(changes), items))
        return tuple(base.items()), tuple(frames)

    return {"ordinary": build(False), "adverse": build(True)}
