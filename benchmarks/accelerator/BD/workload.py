"""Rainfall tiles for the outdoor displays of a garden centre."""

from random import Random


# Each row in the forecast feed covers one quarter hour.
_FIELDS = tuple((f"chance{i}", f"local{i}", f"regional{i}") for i in range(32))


def label():
    return "Garden centre visit rainfall display"


def score(item, read):
    start, extra = divmod(item, 8)
    total = 0
    for i in range(start, start + extra + 1):
        chance, local, regional = _FIELDS[i]
        probability = read(chance)
        if probability:
            depth = read(local)
            if depth < 0:
                depth = read(regional)
            total += probability * depth
    return total


def post(value):
    # Expected depth in 0.0001 mm to tenths of a millimetre, half up.
    return (value + 500) // 1000


def special(payload):
    initial, frames = payload
    weather = dict(initial)
    slot = [-1] * 32
    prefix = [0] * 33
    cache = [None] * 256
    replies = []
    for changes, items in frames:
        if changes or not replies:
            weather.update(changes)
            first, last = 32, -1
            running = 0
            for i, (chance, local, regional) in enumerate(_FIELDS):
                contribution = weather[chance]
                if contribution:
                    amount = weather[local]
                    contribution *= weather[regional] if amount < 0 else amount
                if contribution != slot[i]:
                    slot[i] = contribution
                    if first == 32:
                        first = i
                    last = i
                running += contribution
                prefix[i + 1] = running

            # A visit includes at most eight slots. Invalidate a contiguous
            # superset of the affected start rows, each with eight durations.
            if last >= 0:
                lo = max(0, first - 7) * 8
                hi = (last + 1) * 8
                cache[lo:hi] = [None] * (hi - lo)

        line = []
        for item in items:
            shown = cache[item]
            if shown is None:
                start = item >> 3
                end = start + (item & 7) + 1
                shown = (prefix[end] - prefix[start] + 500) // 1000
                cache[item] = shown
            line.append(shown)
        replies.append(tuple(line))
    return tuple(replies)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def forecast(i, centre, unsettled):
        # Rain bands recur across a trading day. Local depth forecasts can
        # cover the first three hours and occasionally have a missing tile.
        distance = abs(i - centre)
        if unsettled:
            distance = min(distance, abs(i - (centre + 15)), abs(i - (centre - 15)))
        chance = min(100, max(0, 80 - 12 * distance + draw(31) - 15))
        depth = max(1, 50 - 5 * distance + draw(21) - 10)
        regional = depth * (3 if unsettled else 1)
        local = -1
        if i < 12 and draw(4 if unsettled else 10):
            local = max(0, regional + draw(25) - 12)
        return chance, local, regional

    def panels():
        # Three wall signs and a scrollable visit planner. A tile encodes
        # a start slot and a visit length of one to eight quarter hours.
        items = []
        for offset in (0, 6, 13):
            for start in range(offset, offset + 12):
                items.extend(start * 8 + extra for extra in (1, 3, 5, 7))
        offset = draw(14)
        length = 8 + draw(5)
        for start in range(offset, offset + length):
            items.extend(start * 8 + extra for extra in (0, 1, 2, 3))
        return tuple(items)

    def stream(unsettled):
        centre = 5 + draw(10)
        fields = {}
        for i, keys in enumerate(_FIELDS):
            fields.update(zip(keys, forecast(i, centre, unsettled)))
        initial = tuple(fields.items())
        frames = []
        for frame in range(32):
            updates = []
            # Full forecast revisions are periodic on a steady day.
            if frame and (unsettled or frame % 8 == 0):
                centre = max(5, min(23, centre + draw(7) - 3))
                positions = range(32)
            elif frame and frame % 5:
                # Routine corrections arrive for one short stretch at a time.
                first = draw(30)
                positions = range(first, first + 1 + draw(3))
            else:
                positions = ()
            for i in positions:
                readings = forecast(i, centre, unsettled)
                for key, value in zip(_FIELDS[i], readings):
                    if fields[key] != value:
                        fields[key] = value
                        updates.append((key, value))
            frames.append((tuple(updates), panels()))
        return initial, tuple(frames)

    return {"ordinary": stream(False), "adverse": stream(True)}
