"""The sample covers up to seven leading divisions across the middle update.
True means a strict majority of their bulletins repeat. False means no
majority or no update. A wave of venue changes at midstream can hide reuse.
"""


def group(payload):
    if len(payload) < 2:
        return False
    middle = len(payload) // 2
    before, after = payload[middle - 1], payload[middle]
    count = min(7, len(before), len(after))
    repeats = sum(before[i] == after[i] for i in range(count))
    return 2 * repeats > count
