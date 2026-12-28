"""Rank overlapping home energy report entries by excess consumption."""

from itertools import combinations
from random import Random


_CHANNELS = (
    ("heat_wh", "heat_ref"), ("water_wh", "water_ref"),
    ("range_wh", "range_ref"), ("laundry_wh", "laundry_ref"),
    ("charger_wh", "charger_ref"), ("tools_wh", "tools_ref"),
    ("fridge_wh", "fridge_ref"), ("fans_wh", "fans_ref"),
    ("office_wh", "office_ref"), ("media_wh", "media_ref"),
    ("lights_wh", "lights_ref"), ("network_wh", "network_ref"),
)
_PEAK_WH = (1000, 750, 1200, 640, 1800, 480, 50, 90, 150, 125, 75, 40)
_PANELS = (
    (0, 1, 2, 3, 4, 5),           # large intermittent loads
    (1, 2, 3, 6, 7, 10),          # kitchen and utility
    (0, 5, 7, 8, 9, 10, 11),      # work and living areas
    (6, 7, 8, 9, 10, 11),         # background loads
    (0, 1, 3, 4, 6, 7, 11),       # overnight
)
_WINNERS = 8


def label():
    return "Home energy report panels"


def k():
    return _WINNERS


def score(item, read):
    excess = 0
    while item:
        bit = item & -item
        meter, reference = _CHANNELS[bit.bit_length() - 1]
        measured = read(meter)
        if measured >= 0:
            excess += measured - read(reference)
        item ^= bit
    return excess


def post(value):
    """Report positive excess in hundredths of a kWh, rounding halves up."""
    return (value + 5) // 10 if value > 0 else 0


def _subsets(values, bias):
    sums = [bias]
    for amount in values:
        if amount:
            sums += [s + amount for s in sums]
        else:
            sums += sums
    return sums


def special(payload):
    initial, frames = payload
    current = dict(initial)
    old_low = old_high = old_items = None
    answers = []
    for changes, items in frames:
        if not changes and items == old_items:
            answers.append(answers[-1])
            continue
        current.update(changes)
        net = [v - current[ref] if (v := current[meter]) >= 0 else 0
               for meter, ref in _CHANNELS]
        low, high = net[:6], net[6:]
        if low == old_low and high == old_high and items == old_items:
            answers.append(answers[-1])
            continue
        if low != old_low:
            # Add the rounding bias exactly once, before combining the halves.
            left = _subsets(low, 5)
            old_low = low
        if high != old_high:
            right = _subsets(high, 0)
            old_high = high
        points = [n // 10 if (n := left[m & 63] + right[m >> 6]) >= 10 else 0
                  for m in items]
        order = sorted(range(len(items)), key=points.__getitem__, reverse=True)
        answers.append(tuple(order[:_WINNERS]))
        old_items = items
    return tuple(answers)


def _items(panels):
    # Each panel has individual entries, pair subtotals and a whole panel total.
    items = []
    for channels in panels:
        bits = tuple(1 << i for i in channels)
        items.extend(bits)
        items.extend(a | b for a, b in combinations(bits, 2))
        items.append(sum(bits))
    return tuple(items)


def _stream(pick, archive):
    def reference(i):
        return _PEAK_WH[i] * (20 + pick(41)) // 100

    def reading(i):
        if pick(24) == 0:
            return -1
        if i < 6:
            return 0 if pick(3) == 0 else _PEAK_WH[i] * (30 + pick(71)) // 100
        return _PEAK_WH[i] * (25 + pick(36)) // 100

    def interval():
        fields = []
        for i, (meter, ref) in enumerate(_CHANNELS):
            fields.extend(((meter, reading(i)), (ref, reference(i))))
        return tuple(fields)

    def custom_panel():
        available = list(range(len(_CHANNELS)))
        return tuple(available.pop(pick(len(available))) for _ in range(6 + pick(3)))

    initial = interval()
    frames = []
    focus = 0 if archive else pick(len(_PANELS))
    for frame in range(36 + pick(5)):
        if archive:
            # Each interval has its own readings, reference values and views.
            changes = interval() if frame else ()
            panels = tuple(custom_panel() for _ in range(4))
        else:
            changes = []
            if frame and pick(9):
                i = pick(6) if pick(5) else 6 + pick(6)
                changes.append((_CHANNELS[i][0], reading(i)))
                if pick(3) == 0:
                    j = (i + 1 + pick(11)) % 12
                    changes.append((_CHANNELS[j][0], reading(j)))
                if pick(5) == 0:
                    j = pick(12)
                    changes.append((_CHANNELS[j][1], reference(j)))
            changes = tuple(changes)
            if frame and frame % 6 == 0:
                focus = (focus + 1) % len(_PANELS)
            panels = tuple(_PANELS[(focus + i) % len(_PANELS)] for i in range(4))
        frames.append((changes, _items(panels)))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    return {"ordinary": _stream(pick, False), "adverse": _stream(pick, True)}
