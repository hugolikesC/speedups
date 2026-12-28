"""Locate the first printed placement of an artwork listed on a proof ticket."""

from random import Random


def project(row):
    """A ticket encodes the issuing department and a three-digit artwork number."""
    return 1000 * row[2] + row[3]


def special(rows, requests):
    """Record only requested artworks, once each, in print order."""
    pending = set(requests)
    found = {}
    for index, row in enumerate(rows):
        number = 1000 * row[2] + row[3]
        if number in pending:
            found[number] = index
            pending.remove(number)
            if not pending:
                break
    return tuple(found.get(number, -1) for number in requests)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def mix(values):
        for i in range(len(values) - 1, 0, -1):
            j = draw(i + 1)
            values[i], values[j] = values[j], values[i]

    departments = list(range(1, 65))
    mix(departments)
    placements = []
    corrections = [1, 2, 1]  # two reviews of the masthead and one of the legend
    opening = []
    page = 0
    for section, dept in enumerate(departments):
        pages = 1 + draw(3)
        submitted = list(range(1, 6 * pages + 2))
        # The proof tickets refer to submissions, before any panel is placed.
        corrections.append(dept * 1000 + submitted[draw(len(submitted))])
        if section < 2:
            opening.extend((1, 2))
            opening.extend(dept * 1000 + serial for serial in submitted)

        # One panel is withdrawn from each section. Keep a cancellation check
        # from the opening section on the corrections list.
        removed = submitted.pop(draw(len(submitted)))
        if section == 0:
            corrections.append(dept * 1000 + removed)
        mix(submitted)

        for _ in range(pages):
            page += 1
            placements.append((page, dept, 0, 1, 12, 10, 186, 14))
            for slot in range(6):
                x = 12 + (slot % 2) * 96
                y = 30 + (slot // 2) * 82
                placements.append((page, dept, dept, submitted.pop(), x, y, 90, 76))
            placements.append((page, dept, 0, 2, 12, 277, 186, 10))

    mix(corrections)
    layout = tuple(placements)
    return {"ordinary": (layout, tuple(corrections)),
            "adverse": (layout, tuple(opening))}
