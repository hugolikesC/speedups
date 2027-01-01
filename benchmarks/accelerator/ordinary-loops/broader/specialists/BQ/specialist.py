"""Count items moved to maintain a picking shelf, using runs at its limits.

Measure stock above the reserve. At zero, every further pick needs an
equal top-up and leaves stock unchanged. At a full shelf, every further
receipt goes straight to overflow. Consume these runs on the same iterator
as the ordinary moves, checking both limits again on a change of direction.
This takes one pass and constant extra space.
"""


def total(opening, reserve, capacity, changes):
    level = opening - reserve
    width = capacity - reserve
    if width == 0 and level == 0:
        return sum(map(abs, changes))

    moved = 0
    if width < 0:
        # With conflicting limits, the reserve test takes priority.
        for amount in changes:
            level += amount
            target = 0 if level < 0 else width
            moved += abs(target - level)
            level = target
        return moved

    events = iter(changes)
    for amount in events:
        level += amount
        if level <= 0:
            moved -= level
            # Starting at zero, the first receipt is itself the new
            # level. It may exceed the entire available space.
            for level in events:
                if level > 0:
                    break
                moved -= level
            else:
                return moved

        if level >= width:
            moved += level - width
            for amount in events:
                if amount < 0:
                    level = width + amount
                    if level < 0:
                        moved -= level
                        level = 0
                    break
                moved += amount
            else:
                return moved
    return moved
