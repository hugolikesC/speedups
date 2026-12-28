"""True suggests reuse when at least half the sampled layers retain their names
and sheet prefixes across the first two polls. False indicates little evidence
of reuse. Edits beyond the sampled prefixes can hide widespread changes.
"""


def group(payload):
    frames = payload[1]
    if len(frames) < 2:
        return False
    before, after = frames[:2]
    count = min(10, len(before), len(after))
    matches = 0
    for i in range(count):
        name, old = before[i]
        other, new = after[i]
        if name == other and old[:24] == new[:24]:
            matches += 1
    return count > 0 and 2 * matches >= count
