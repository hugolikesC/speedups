"""How much vertical space does a three-column news feed lose when section headings span all columns?"""


def initial(seed):
    return seed % 25, 48 + seed % 57, seed % 51, seed % 37, seed % 23, 0


def step(slot, base, left, middle, right, blank):
    if slot == 24:
        top = left if left >= middle else middle
        if right > top:
            top = right
        blank += 3 * top - left - middle - right
        left = top + 42
        middle = left
        right = left
        slot = 0
    else:
        height = base + (slot * 73 + 17) % 161
        if left <= middle and left <= right:
            left += height
        elif middle <= right:
            middle += height
        else:
            right += height
        slot += 1
    return slot, base, left, middle, right, blank


def control(state, ticks):
    slot, base, left, middle, right, blank = state
    columns = [left, middle, right]
    while ticks:
        count = min(ticks, 25 - slot)
        repeat = ticks // 25 if count == 25 and columns[0] == columns[1] == columns[2] else 1
        start = columns[0]
        for j in range(slot, min(slot + count, 24)):
            columns[columns.index(min(columns))] += base + (73 * j + 17) % 161
        slot += count
        if slot == 25:
            top = max(columns)
            blank += repeat * (3 * top - sum(columns))
            # Each subsequent section begins with three level columns.
            columns = [start + repeat * (top + 42 - start)] * 3
            slot = 0
        ticks -= count * repeat
    return slot, base, columns[0], columns[1], columns[2], blank
