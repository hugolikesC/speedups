"""Estimate changes in 4 x 400 metre relay times from paired trials."""

SOURCE = "sum((front[1] + back[3]) - (front[2] + front[3] + back[0] + back[1]) for front in openers for back in finishers if back[2] == front[0])"


def direct(data):
    openers = data["openers"]
    finishers = data["finishers"]
    return sum((front[1] + back[3]) - (front[2] + front[3] + back[0] + back[1]) for front in openers for back in finishers if back[2] == front[0])


def generate(seed, n):
    """Build two equally long timing sheets from independent relay pools."""
    state = 1 + seed % 2147483646

    def draw(bound):
        nonlocal state
        state = 48271 * state % 2147483647
        return state * bound // 2147483647

    def trial(pace, gain, start_delay):
        first = pace + start_delay + draw(501) - 250
        second = pace + draw(501) - 250
        previous = first + second
        first += draw(181) - 90 - gain
        second += draw(181) - 90 - gain
        return previous, first, second

    openers = []
    finishers = []
    sizes = (2, 2, 3, 3, 4, 5, 8, 11)
    pool = 0
    while len(openers) < n or len(finishers) < n:
        pool += 1
        pace = 5100 + draw(1701)
        gain = draw(81) - 35
        # Larger squads typically try more combinations in both halves.
        size = sizes[draw(len(sizes))]
        starts = min(n - len(openers), size + draw(3))
        ends = min(n - len(finishers), size + draw(3))
        for _ in range(starts):
            previous, first, second = trial(pace, gain, 65)
            openers.append((pool, previous, first, second))
        for _ in range(ends):
            previous, third, fourth = trial(pace, gain, 0)
            finishers.append((third, fourth, pool, previous))

    # Simulate a second timing sheet arriving in mixed heat order.
    for i in range(n - 1, 0, -1):
        j = draw(i + 1)
        finishers[i], finishers[j] = finishers[j], finishers[i]
    return {"openers": tuple(openers), "finishers": tuple(finishers)}
