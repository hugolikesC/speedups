"""Service reservations for individual tote retrievals in a warehouse."""

from operator import itemgetter
from random import Random


_LEVELS = 20
_BAYS = 60
_PER_AISLE = _LEVELS * _BAYS * 2
# Aisles, horizontal startup and pitch, lift startup and pitch, transfer.
_STANDARD = (8, 8, 5, 12, 10, 60)
_CARTON = (4, 12, 8, 16, 14, 100)
_DIVIDE = _STANDARD[0] * _PER_AISLE
_BINS = _DIVIDE + _CARTON[0] * _PER_AISLE


def label():
    return "Warehouse tote retrieval reservations"


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    # Frequently picked supplies are concentrated near the induction ports.
    popular = []
    for _ in range(64):
        aisle, level, bay = pick(_STANDARD[0]), pick(5), pick(12)
        popular.append(aisle * _PER_AISLE + 2 * (level * _BAYS + bay) + pick(2))

    def regular():
        if pick(5) < 3:
            return popular[pick(len(popular))]
        return pick(_DIVIDE)

    def cartons(n):
        return tuple(_DIVIDE + pick(_BINS - _DIVIDE) for _ in range(n))

    # Monitor the same standing queue, occasionally switching the display
    # to an urgent carton order. The standing queue survives the interruption.
    pending = [regular() for _ in range(144 + pick(49))]
    ordinary = []
    for period in range(7):
        for _ in range(4):
            if ordinary:
                action = pick(8)
                if action >= 5:
                    completed = 1 + pick(6)
                    del pending[:completed]
                    pending.extend(regular() for _ in range(completed))
                elif action >= 3:
                    pending[pick(len(pending))] = regular()
            ordinary.append(((), tuple(pending)))
        if period < 6:
            for _ in range(1 + pick(2)):
                ordinary.append(((), cartons(72 + pick(65))))

    # A busy desk checks a new wave after each interruption. Standard
    # stock is spread across the racks and dispatch clears larger groups.
    adverse = []
    for period in range(9):
        n = 144 + pick(49)
        pending = [pick(_DIVIDE) for _ in range(n)]
        adverse.append(((), tuple(pending)))
        completed = n // 3 + pick(n // 3)
        del pending[:completed]
        pending.extend(pick(_DIVIDE) for _ in range(completed))
        adverse.append(((), tuple(pending)))
        if period < 8:
            for _ in range(2):
                adverse.append(((), cartons(128 + pick(81))))
    return {"ordinary": ((), tuple(ordinary)), "adverse": ((), tuple(adverse))}


def score(item):
    """Round trip in tenths of a second, with concurrent horizontal and lift motion."""
    aisle, local = divmod(item, _PER_AISLE)
    level, bay = divmod(local // 2, _BAYS)
    _, x0, dx, y0, dy, transfer = _STANDARD if aisle < _STANDARD[0] else _CARTON
    horizontal = x0 + (bay + 1) * dx
    lift = y0 + (level + 1) * dy
    return transfer + 2 * max(horizontal, lift)


def post(value):
    """Reserve complete five-second slots, rounding any fraction up."""
    return (value + 49) // 50


def _layout(spec):
    # Rounding after doubling and adding the transfer cost is monotone.
    # The slower axis sets the larger of the two rounded reservations.
    count, x0, dx, y0, dy, transfer = spec
    horizontal = bytes(post(transfer + 2 * (x0 + x * dx)) for x in range(1, _BAYS + 1))
    sides = bytearray(2 * _BAYS)
    sides[0::2] = sides[1::2] = horizontal
    levels = []
    end = 0
    for level in range(1, _LEVELS + 1):
        minimum = post(transfer + 2 * (y0 + level * dy))
        # The lift dominates a growing prefix of the horizontal profile.
        while end < _BAYS and horizontal[end] <= minimum:
            end += 1
        levels.append(bytes((minimum,)) * (2 * end) + sides[2 * end:])
    return b"".join(levels) * count


def special(payload):
    _, frames = payload
    slots = _layout(_STANDARD) + _layout(_CARTON)
    # Keep one exact previous panel per equipment class. The first bin
    # chooses where to look, even for a panel containing both classes.
    previous = [None, None]
    saved = [None, None]
    replies = []
    for _, items in frames:
        slot = int(items[0] >= _DIVIDE)
        if items != previous[slot]:
            # A valid panel contains at least eight positions.
            saved[slot] = itemgetter(*items)(slots)
            previous[slot] = items
        replies.append(saved[slot])
    return tuple(replies)
