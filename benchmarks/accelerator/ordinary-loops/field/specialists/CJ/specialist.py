"""Count chronological log rows with one previous offset per row.

A decrease settles the row immediately. Reaching the end with a previous
value means at least one event was present and every comparison passed.
The loop parses each needed field once and creates no adjacent pairs.
"""


def total(text):
    ordered = 0
    for line in text.splitlines():
        previous = None
        for field in line.split():
            current = int(field)
            if previous is not None and current < previous:
                break
            previous = current
        else:
            if previous is not None:
                ordered += 1
    return ordered
