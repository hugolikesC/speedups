"""Prioritize parcels for eight destination pairs on a packing conveyor."""

from heapq import heappush, heapreplace
from random import Random


def label():
    return "Conveyor bin packing"


def k():
    return 8


def _item(lane, volume, mass, span):
    # Scanner record, from high to low: cubic cm, grams, longest cm, lane.
    return (volume << 27) | (mass << 11) | (span << 3) | lane


def _fits(read, bin_name, volume, mass, span):
    return (volume <= read(bin_name + "_cc")
            and mass <= read(bin_name + "_g")
            and span <= read(bin_name + "_cm"))


def score(item, read):
    lane = str(item & 7)
    volume = item >> 27
    mass = (item >> 11) & 32767
    span = (item >> 3) & 127
    if _fits(read, "p" + lane, volume, mass, span):
        return volume
    if volume > 1500 and _fits(read, "r" + lane, volume, mass, span):
        return volume - 1500
    return 0


def post(value):
    """Charge the cleared space in whole litre bands, rounding upward."""
    return (value + 999) // 1000


def special(payload):
    initial, frames = payload
    count = k()
    # The spare top bit in each measurement is set only in the bin limits.
    guards = (1 << 47) | (1 << 26) | (1 << 10)
    limits = [guards | 7] * 16
    parts = {"cc": (27, ~(1048575 << 27)),
             "g": (11, ~(32767 << 11)), "cm": (3, ~(127 << 3))}

    def update(changes):
        for field, value in changes:
            slot = int(field[1]) + (8 if field[0] == "r" else 0)
            shift, keep = parts[field[3:]]
            limits[slot] = (limits[slot] & keep) | (value << shift)

    update(initial)
    answers = []
    for changes, items in frames:
        update(changes)
        winners = []
        minimum = 1 << 27
        reserve_penalty = 1500 << 27
        for pos, item in enumerate(items):
            # A later tie cannot displace any earlier winner.
            if item < minimum:
                continue
            lane = item & 7
            if (limits[lane] - item) & guards == guards:
                credit = item >> 27
            elif (item >= minimum + reserve_penalty
                  and (limits[lane + 8] - item) & guards == guards):
                credit = (item >> 27) - 1500
            else:
                continue
            entry = ((credit + 999) // 1000, -pos)
            if len(winners) < count:
                heappush(winners, entry)
                if len(winners) < count:
                    continue
            else:
                heapreplace(winners, entry)
            minimum = (1000 * winners[0][0] + 1) << 27

        indices = [-p for _, p in sorted(winners, reverse=True)]
        if len(indices) < count:
            # Among the first k positions there are enough zero-credit rows.
            used = set(indices)
            indices.extend(i for i in range(count) if i not in used)
            del indices[count:]
        answers.append(tuple(indices))
    return tuple(answers)


def cases(seed):
    random = Random(seed).random

    def between(lo, hi):
        return lo + int(random() * (hi - lo + 1))

    def parcel(lane, heavy):
        if heavy:
            a, b, c = between(20, 58), between(12, 35), between(8, 25)
            density = between(270, 600)
        else:
            a, b, c = between(12, 45), between(8, 30), between(5, 24)
            density = between(80, 420)
        volume = a * b * c
        grams = 100 + volume * density // 1000
        return _item(lane, volume, grams, max(a, b, c))

    def balances(busy):
        if busy:
            return between(13500, 42000), between(1200, 6400), between(31, 47)
        return between(38000, 105000), between(12000, 24000), between(35, 60)

    def fields(slot, values):
        prefix = ("p" if slot < 8 else "r") + str(slot % 8) + "_"
        return tuple((prefix + unit, value) for unit, value in zip(("cc", "g", "cm"), values))

    def stream(busy):
        bins = [balances(busy) for _ in range(16)]
        initial = tuple(pair for i, row in enumerate(bins) for pair in fields(i, row))
        catalog = tuple(parcel(i % 8, False) for i in range(24))
        frames = []
        for frame in range(32):
            changes = []
            if frame:
                available = list(range(16))
                for _ in range(between(8, 14) if busy else between(0, 3)):
                    slot = available.pop(between(0, len(available) - 1))
                    free, grams, span = bins[slot]
                    if free < 10000 or grams < 1600 or between(1, 6) == 1:
                        bins[slot] = balances(busy)
                        changes.extend(fields(slot, bins[slot]))
                    else:
                        free -= between(500, 9000)
                        grams -= between(100, 1500)
                        bins[slot] = free, grams, span
                        changes.extend(fields(slot, (free, grams)))
            items = []
            for _ in range(between(150, 220)):
                if between(1, 100) <= (8 if busy else 60):
                    items.append(catalog[between(0, len(catalog) - 1)])
                else:
                    items.append(parcel(between(0, 7), busy))
            frames.append((tuple(changes), tuple(items)))
        return initial, tuple(frames)

    return {"ordinary": stream(False), "adverse": stream(True)}
