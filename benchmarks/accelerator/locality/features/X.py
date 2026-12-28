"""True means a majority of the first three available rehearsal logs at midstream match the preceding revision in place, so search can reuse them. False means fewer matches, a tie or no prior revision. Reordering unchanged logs can hide reuse."""


def group(payload):
    if len(payload) < 2:
        return False
    middle = len(payload) // 2
    previous = payload[middle - 1]
    current = payload[middle]
    sample = min(3, len(current))
    retained = 0
    for i in range(min(sample, len(previous))):
        retained += current[i] == previous[i]
    return 2 * retained > sample
