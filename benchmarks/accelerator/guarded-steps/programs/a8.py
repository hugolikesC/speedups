"""How often do two connected chambers return to equal occupancy under random particle exchange?"""


def initial(seed):
    particles = 128 + 2 * (seed % 65)
    return seed + 1, particles, (seed // 11) % (particles + 1), 0, 0


def step(stream, particles, left, returns, imbalance_sum):
    stream = stream * 16807 % 2147483647
    pick = stream * particles // 2147483647
    if pick < left:
        left -= 1
    else:
        left += 1
    imbalance = 2 * left - particles
    if imbalance == 0:
        returns += 1
    imbalance_sum += imbalance * imbalance
    return stream, particles, left, returns, imbalance_sum


def control(state, ticks):
    stream, particles, left, returns, imbalance_sum = state
    for _ in range(ticks):
        stream = stream * 16807 % 2147483647
        # Compare the scaled numerator directly to avoid a quotient.
        if stream * particles < left * 2147483647:
            left -= 1
        else:
            left += 1
        delta = left + left - particles
        if delta == 0:
            returns += 1
        imbalance_sum += delta * delta
    return stream, particles, left, returns, imbalance_sum
