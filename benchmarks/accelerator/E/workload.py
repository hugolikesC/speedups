"""Size homogeneous conveyor tote loads for a 48-position packing carousel."""

from bisect import bisect_left, bisect_right
from random import Random


PACKS = (1, 2, 3, 4, 6, 8, 12, 16, 24, 48)
MAX_CODE = (1 << 24) - 1


def label():
    return "Conveyor tote loads for a carousel packer"


def _places(x, y, z, a, b, c, tip):
    """Best uniform grid, with the third carton dimension normally upright."""
    xa, xb, ya, yb = x // a, x // b, y // a, y // b
    normal = (z // c) * max(xa * yb, xb * ya)
    if not tip:
        return normal
    xc, yc = x // c, y // c
    return max(normal,
               (z // a) * max(xb * yc, xc * yb),
               (z // b) * max(xa * yc, xc * ya))


def score(item, read):
    lane = f"L{(item >> 5) & 7}_"
    if not read(lane + "on"):
        return 0
    by_mass = read(lane + "g") // (item >> 8)
    if not by_mass:
        return 0
    carton = f"C{(item >> 1) & 15}_"
    tip = item & 1
    z, c = read(lane + "z"), read(carton + "z")
    if c > z and not tip:
        return 0
    places = _places(read(lane + "x"), read(lane + "y"), z,
                     read(carton + "x"), read(carton + "y"), c, tip)
    return min(places, by_mass)


def post(value):
    """Choose the largest feasible group that divides the carousel evenly."""
    return PACKS[bisect_right(PACKS, value) - 1] if value > 0 else 0


def _first_group(tote, carton, tip):
    x, y, z, _, _ = tote
    a, b, c = carton
    if not tip and c > z:
        return len(PACKS)
    places = _places(x, y, z, a, b, c, tip)
    return len(PACKS) - bisect_right(PACKS, places)


def _ceilings(tote):
    load = tote[3] if tote[4] else 0
    # A group of p fits the lift if mass <= load // p. Include every possible
    # low byte at that mass. The final ceiling represents diversion.
    return tuple(((load // p) << 8) | 255 for p in reversed(PACKS)) + (MAX_CODE,)


def special(payload):
    """Reuse geometric limits and the exact mass interval for the last group."""
    initial, frames = payload
    fields = dict(initial)
    columns = {"x": 0, "y": 1, "z": 2, "g": 3, "on": 4}
    totes = [[fields[f"L{i}_{attr}"] for attr in columns] for i in range(8)]
    cartons = [[fields[f"C{i}_{attr}"] for attr in "xyz"] for i in range(16)]
    groups = PACKS[::-1] + (0,)
    ceilings = [None] * 8
    first = [None] * 256
    intervals = [None] * 256
    answers = []

    for changes, items in frames:
        for name, value in changes:
            owner, attr = name.split("_")
            index = int(owner[1:])
            lane = owner[0] == "L"
            record = (totes if lane else cartons)[index]
            column = columns[attr]
            if record[column] == value:
                continue
            record[column] = value
            if lane:
                row = slice(index * 32, (index + 1) * 32)
                intervals[row] = [None] * 32
                if column >= 3:
                    ceilings[index] = None
                else:
                    first[row] = [None] * 32
            else:
                # Both orientations in every lane use this carton profile.
                for bit in (0, 1):
                    keys = slice(2 * index + bit, None, 32)
                    first[keys] = intervals[keys] = [None] * 8

        out = []
        for item in items:
            key = item & 255
            hit = intervals[key]
            if hit is not None and hit[0] < item <= hit[1]:
                out.append(hit[2])
                continue

            line = key >> 5
            bounds = ceilings[line]
            if bounds is None:
                bounds = ceilings[line] = _ceilings(totes[line])
            if item > bounds[-2]:
                interval = bounds[-2], MAX_CODE, 0
            else:
                start = first[key]
                if start is None:
                    box = cartons[(key >> 1) & 15]
                    start = first[key] = _first_group(totes[line], box, key & 1)
                rank = bisect_left(bounds, item, start)
                lower = bounds[rank - 1] if rank > start else 0
                interval = lower, bounds[rank], groups[rank]
            intervals[key] = interval
            out.append(interval[2])
        answers.append(tuple(out))
    return tuple(answers)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def tote(line):
        x, y = ((360, 260), (550, 360), (740, 540))[pick(3)]
        z, load = 150 + 10 * pick(21), 6000 + 500 * pick(37)
        return ((f"L{line}_x", x), (f"L{line}_y", y),
                (f"L{line}_z", z), (f"L{line}_g", load))

    sizes = tuple((80 + 10 * pick(19), 50 + 10 * pick(13), 50 + 10 * pick(26))
                  for _ in range(16))
    fields = []
    for line in range(8):
        fields.extend(tote(line))
        fields.append((f"L{line}_on", 1))
    for box, (a, b, c) in enumerate(sizes):
        fields.extend(((f"C{box}_x", a), (f"C{box}_y", b), (f"C{box}_z", c)))
    initial = tuple(fields)

    def package(mixed):
        box = pick(16)
        a, b, c = sizes[box]
        density = 80 + pick(1500 if mixed else 820)  # grams per litre
        mass = 40 + a * b * c * density // 1_000_000
        return (mass << 8) | (pick(8) << 5) | (box << 1) | pick(2)

    popular = tuple(package(False) for _ in range(24))

    def stream(mixed):
        frames = []
        paused = None
        share = 0.08 if mixed else 0.70
        for wave in range(28):
            changes = []
            if wave:
                if paused is not None:
                    changes.append((f"L{paused}_on", 1))
                    paused = None
                elif draw() < 0.12:
                    paused = pick(8)
                    changes.append((f"L{paused}_on", 0))

                if mixed:
                    lanes = list(range(8))
                    for _ in range(3 + pick(4)):
                        changes.extend(tote(lanes.pop(pick(len(lanes)))))
                elif draw() < 0.35:
                    line = pick(8)
                    if pick(2):
                        changes.extend(tote(line))
                    else:
                        changes.append((f"L{line}_g", 6000 + 500 * pick(37)))
                if draw() < (0.35 if mixed else 0.10):
                    box = pick(16)
                    changes.append((f"C{box}_z", sizes[box][2] + 5 * (pick(5) - 2)))

            items = tuple(popular[pick(len(popular))] if draw() < share else package(mixed)
                          for _ in range(164 + pick(73)))
            frames.append((tuple(changes), items))
        return initial, tuple(frames)

    return {"ordinary": stream(False), "adverse": stream(True)}
