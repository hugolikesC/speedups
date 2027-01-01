"""How many customers can a five-dollar snack stand serve using only the change in its drawer?"""


def initial(seed):
    return seed + 101, seed % 7, seed // 7 % 6, 0, 0


def step(source, fives, tens, sold, refused):
    source = (214013 * source + 2531011) % 2147483648
    ticket = source // 65536 % 100
    if ticket < 48:
        fives += 1
        sold += 1
    elif ticket < 82:
        if fives > 0:
            fives -= 1
            tens += 1
            sold += 1
        else:
            refused += 1
    elif tens > 0 and fives > 0:
        tens -= 1
        fives -= 1
        sold += 1
    elif fives >= 3:
        fives -= 3
        sold += 1
    else:
        refused += 1
    return source, fives, tens, sold, refused


def control(state, ticks):
    source, fives, tens, sold, refused = state
    misses = 0
    for _ in range(ticks):
        source = (214013 * source + 2531011) & 2147483647
        choice = (source >> 16) % 100
        if choice < 48:
            fives += 1
        elif not fives:
            misses += 1
        elif choice < 82:
            tens += 1
            fives -= 1
        elif tens:
            tens -= 1
            fives -= 1
        elif fives >= 3:
            fives -= 3
        else:
            misses += 1
    return source, fives, tens, sold + ticks - misses, refused + misses
