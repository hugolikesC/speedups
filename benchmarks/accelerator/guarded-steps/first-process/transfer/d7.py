"""How many bytes does a recorder need for repeated readings encoded as one-byte values and one-byte counts?"""


def initial(seed):
    return seed + 11, 0, 0, 0, 0, 0


def step(source, remaining, value, count, size, changes):
    sample = value
    if remaining == 0:
        source = (source * 16807 + 97) % 2147483647
        remaining = 1 + source % 601
        sample = source // 601 % 8
    remaining -= 1
    if count == 0 or count == 255 or sample != value:
        if count > 0 and sample != value:
            changes += 1
        size += 2
        count = 1
        value = sample
    else:
        count += 1
    return source, remaining, value, count, size, changes


def control(state, ticks):
    source, remaining, value, count, size, changes = state
    while ticks:
        if not remaining:
            source = (source * 16807 + 97) % 2147483647
            q, r = divmod(source, 601)
            remaining = r + 1
            new = q % 8
            if new != value:
                if count:
                    changes += 1
                count = 0
                value = new
        run = min(ticks, remaining)
        if not count:
            size += 2
        extra, last = divmod(count + run - 1, 255)
        size += 2 * extra
        count = last + 1
        ticks -= run
        remaining -= run
    return source, remaining, value, count, size, changes
