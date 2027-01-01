"""How often do two recurring maintenance visits compete for the same service bay?"""


def initial(seed):
    first = 3 + seed % 13
    second = 4 + seed // 13 % 15
    return (first, second, seed // 195 % first, seed // 2925 % second, 0, 0)


def step(first, second, due_a, due_b, occupied, conflicts):
    if due_a == 0 or due_b == 0:
        occupied += 1
        if due_a == 0 and due_b == 0:
            conflicts += 1
    due_a = (due_a + first - 1) % first
    due_b = (due_b + second - 1) % second
    return (first, second, due_a, due_b, occupied, conflicts)


def control(state, ticks):
    from math import gcd

    first, second, due_a, due_b, occupied, conflicts = state
    a = (ticks + first - 1 - due_a) // first
    b = (ticks + second - 1 - due_b) // second
    common = gcd(first, second)
    offset = due_b - due_a
    overlap = 0
    if offset % common == 0:
        # Find the first visit on route A that is also due on route B.
        cycle = second // common
        visit = 0
        if cycle > 1:
            visit = (offset // common * pow(first // common, -1, cycle)) % cycle
        start = due_a + first * visit
        interval = first * cycle
        overlap = (ticks + interval - 1 - start) // interval
    return (first, second, (due_a - ticks) % first, (due_b - ticks) % second,
            occupied + a + b - overlap, conflicts + overlap)
