"""Room suggestions for a community hall's weekly activity planner."""

from random import Random


_OPEN = tuple(f"open_{slot}" for slot in range(21))
_SEATS = tuple(tuple(f"{layout}_{room}" for room in range(1, 9))
               for layout in ("rows", "tables", "circle"))


def label():
    return "Community hall room suggestions and spare seats"


def score(item, read):
    """Pack the first suitable room and the number of unused seats."""
    layout, slot = divmod(item >> 8, 21)
    size = (item & 255) + 1
    available = read(_OPEN[slot])
    for index, field in enumerate(_SEATS[layout]):
        if available & (1 << index):
            capacity = read(field)
            if capacity >= size:
                return (index + 1) * 256 + capacity - size
    return 0


def post(value):
    """Display the room and space for up to two more groups of six."""
    room, spare = divmod(value, 256)
    return 10 * room + min(2, spare // 6)


def _four(values, fields, start):
    # Each room supplies a prefix over party sizes 1 through its capacity.
    prefixes = []
    for index in range(start, start + 4):
        capacity = values[fields[index]]
        base = 10 * (index + 1)
        two = max(0, capacity - 12)
        one = max(0, capacity - 6)
        prefixes.append(bytes([base + 2]) * two + bytes([base + 1]) * (one - two)
                        + bytes([base]) * (capacity - one))

    # The second group has a final fallback of "no room" for all sizes.
    choices = [b"" if start == 0 else bytes(256)]
    for mask in range(1, 16):
        bit = mask & -mask
        first = prefixes[bit.bit_length() - 1]
        later = choices[mask - bit]
        choices.append(first + later[len(first):])
    return choices


def special(payload):
    initial, frames = payload
    values = dict(initial)
    slot_for = {field: i for i, field in enumerate(_OPEN)}
    group_for = {field: 2 * layout + i // 4
                 for layout, fields in enumerate(_SEATS)
                 for i, field in enumerate(fields)}
    groups = [None] * 6
    pages = [None] * 63
    lookup = None
    answers = []
    for changes, items in frames:
        if changes or lookup is None:
            slots = []
            for field, new in changes:
                if values[field] == new:
                    continue
                values[field] = new
                if field in slot_for:
                    slots.append(slot_for[field])
                else:
                    groups[group_for[field]] = None

            for mode, fields in enumerate(_SEATS):
                left, right = 2 * mode, 2 * mode + 1
                refresh = slots
                if groups[left] is None:
                    groups[left] = _four(values, fields, 0)
                    refresh = range(21)
                if groups[right] is None:
                    groups[right] = _four(values, fields, 4)
                    refresh = range(21)
                for slot in refresh:
                    mask = values[_OPEN[slot]]
                    early = groups[left][mask & 15]
                    late = groups[right][mask >> 4]
                    pages[21 * mode + slot] = early + late[len(early):]
            lookup = b"".join(pages).__getitem__
        answers.append(tuple(map(lookup, items)))
    return tuple(answers)


def _sample(draw, options, count):
    pool = list(options)
    return tuple(pool.pop(int(draw() * len(pool))) for _ in range(count))


def _calendar(draw, festival):
    def pick(low, high):
        return low + int(draw() * (high - low + 1))

    def openings(slot):
        # The morning, afternoon and evening each have an availability mask.
        chance = 0.48 if festival or slot % 3 == 2 else 0.72
        return sum(1 << room for room in range(8) if draw() < chance)

    def request(layout, slot, size):
        return (21 * layout + slot) * 256 + size - 1

    limits = []
    rooms = tuple(size + pick(-2, 2) for size in (16, 24, 32, 44, 60, 80, 110, 156))
    for fields, percent in zip(_SEATS, (100, 78, 62)):
        for field, size in zip(fields, rooms):
            limits.append((field, size * percent // 100))

    available = [openings(i) for i in range(21)]
    initial = tuple(zip(_OPEN, available)) + tuple(limits)
    # Recurring clubs share shortlists across several views of the same week.
    clubs = tuple(request(pick(0, 2), pick(0, 6) * 3 + pick(1, 2), pick(8, 48))
                  for _ in range(24))
    frames = []
    for frame in range(32):
        edits = []
        if festival:
            for slot in _sample(draw, range(21), pick(8, 16)):
                edits.append((_OPEN[slot], openings(slot)))
            for field, normal in _sample(draw, limits, pick(3, 7)):
                edits.append((field, max(0, normal - pick(0, 12))))
        elif frame % 8:
            for slot in _sample(draw, range(21), pick(1, 3)):
                available[slot] ^= 1 << pick(0, 7)
                edits.append((_OPEN[slot], available[slot]))
            if frame % 5 == 0:
                field, normal = _sample(draw, limits, 1)[0]
                edits.append((field, normal - pick(0, 6)))

        items = []
        for _ in range(pick(140, 190)):
            if draw() < (0.08 if festival else 0.63):
                items.append(clubs[pick(0, 23)])
            else:
                items.append(request(pick(0, 2), pick(0, 20), pick(1, 160)))
        frames.append((tuple(edits), tuple(items)))
    return initial, tuple(frames)


def cases(seed):
    draw = Random(seed).random
    return {"ordinary": _calendar(draw, False), "adverse": _calendar(draw, True)}
