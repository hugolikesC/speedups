"""Trace selected colors through cycling palettes in an indexed image editor."""

from random import Random


def label():
    return ("Inspect each cycling palette along its own preview strip",
            "Scrub a contact sheet of cycling palettes together")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def palette():
        size = (64, 128, 256)[pick(3)]
        # Slot zero is reserved for transparency. Artists choose the order
        # within each ramp independently of the storage order of the colors.
        available = list(range(1, size))
        for i in range(len(available)-1, 0, -1):
            j = pick(i+1)
            available[i], available[j] = available[j], available[i]
        links = list(range(size))
        selected = []
        for _ in range(3 + pick(4)):
            ramp = [available.pop() for _ in range(3 + pick(7))]
            for i, slot in enumerate(ramp):
                links[ramp[i-1]] = slot
            selected.append(ramp[0])
        return tuple(links), tuple(selected), pick(32), 2 + pick(8)

    strips = tuple(palette() for _ in range(4))
    review = tuple((key, slot, offset + frame*stride)
                   for key, (_, markers, offset, stride) in enumerate(strips)
                   for frame in range(16) for slot in markers)

    sheet = tuple(palette() for _ in range(8))
    scrub = tuple((key, slot, offset + frame*stride)
                  for frame in range(16)
                  for key, (_, markers, offset, stride) in enumerate(sheet)
                  for slot in markers[:2])

    return {"ordinary": ("walk", tuple(p[0] for p in strips), review),
            "adverse": ("walk", tuple(p[0] for p in sheet), scrub)}


def special(payload):
    """Discover a cycle only when a request walks all the way around it."""
    kind, versions, requests = payload
    if kind != "walk":
        raise ValueError(kind)
    positions = [{} for _ in versions]
    answers = []
    for key, start, ticks in requests:
        if not ticks:
            answers.append(start)
            continue
        known = positions[key]
        entry = known.get(start)
        if entry is None:
            links = versions[key]
            current = links[start]
            path = [start]
            while current != start and len(path) < ticks:
                path.append(current)
                current = links[current]
            if current != start:
                # The budget ran out, possibly on a path leading into a cycle.
                answers.append(current)
                continue
            ring = tuple(path)
            for i, slot in enumerate(ring):
                known[slot] = ring, i
            offset = 0
        else:
            ring, offset = entry
        answers.append(ring[(offset + ticks) % len(ring)])
    return tuple(answers)
