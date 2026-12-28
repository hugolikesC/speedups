"""True means at least half of desks stay untouched on average across three sampled revisions, counting each edit as a possible desk change. False suggests broader updates. Several edits at one desk can overstate the reach of a revision."""


def group(payload):
    setup, frames = payload
    desks = setup[1]
    n = len(frames)
    if not n:
        return True
    edits = len(frames[n // 4]) + len(frames[n // 2]) + len(frames[3 * n // 4])
    return 2 * edits <= 3 * len(desks)
