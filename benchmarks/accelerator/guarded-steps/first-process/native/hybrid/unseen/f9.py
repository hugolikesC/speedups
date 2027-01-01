"""How much of a backup reaches its destination when a copier grows each successful chunk and halves failed ones?"""


def initial(seed):
    return seed + 1, 4 + seed % 16, 0, 0, 0


def step(stream, blocks, saved, retried, failures):
    stream = (214013 * stream + 2531011) % 2147483648
    allowance = 1 + stream // 256 % 64
    if blocks <= allowance:
        saved += blocks * 256
        if blocks < 64:
            blocks += 1
    else:
        retried += blocks * 256
        failures += 1
        blocks = blocks // 2
    return stream, blocks, saved, retried, failures


def control(state, ticks):
    stream, blocks, saved, retried, failures = state
    good = bad = 0
    for _ in range(ticks):
        stream = (214013 * stream + 2531011) % 2147483648
        if blocks > stream // 256 % 64 + 1:
            bad += blocks
            failures += 1
            blocks //= 2
        else:
            good += blocks
            if blocks < 64:
                blocks += 1
    return stream, blocks, saved + 256 * good, retried + 256 * bad, failures
