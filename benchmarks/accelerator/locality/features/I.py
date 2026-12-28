"""True suggests reusable journal blocks when most of the first three
transitions preserve the first or last 128 bytes. False means weaker
evidence or no transition. A fixed header can hide extensive changes.
"""


def group(payload):
    frames = payload[1]
    if len(frames) < 2:
        return False
    previous = frames[0][0]
    matches = 0
    sample = frames[1:4]
    for journal, view in sample:
        if journal[:128] == previous[:128] or journal[-128:] == previous[-128:]:
            matches += 1
        previous = journal
    return 2 * matches > len(sample)
