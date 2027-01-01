"""How many two-scoop desserts can a shop offer if the scoops must come from different flavor families?"""


def initial(seed):
    fruit = 2 + seed % 17
    chocolate = 1 + seed // 17 % 19
    nut = 1 + seed // 323 % 13
    pairs = fruit * chocolate + fruit * nut + nut * chocolate
    return seed % 7, fruit, chocolate, nut, pairs


def step(slot, fruit, chocolate, nut, pairs):
    if slot < 3:
        pairs += chocolate + nut
        fruit += 1
    elif slot < 5:
        pairs += fruit + nut
        chocolate += 1
    else:
        pairs += fruit + chocolate
        nut += 1
    slot = (slot + 1) % 7
    return slot, fruit, chocolate, nut, pairs


def control(state, ticks):
    slot, fruit, chocolate, nut, pairs = state
    cycles, end = divmod(slot + ticks, 7)
    fruit += 3 * cycles + min(3, end) - min(3, slot)
    nut += 2 * cycles + max(0, end - 5) - max(0, slot - 5)
    chocolate += 2 * cycles + min(2, max(0, end - 3)) - min(2, max(0, slot - 3))
    return end, fruit, chocolate, nut, fruit * nut + (fruit + nut) * chocolate
