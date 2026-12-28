"""Each cue uses two wagons and one bridge. True means an estimated average
below 0.5 edits per cue per revision over up to three early revisions.
False means at least 0.5 or no revision to sample. Uneven wagon use can
make one edit affect most cues.
"""


def group(payload):
    (wagons, cues, _), frames = payload
    revisions = frames[1:4]
    w, c = len(wagons), len(cues)
    # Scale both edit rates by the product of the two row counts.
    total = 0
    for moves, bridges, _ in revisions:
        total += 2 * len(moves) * c + len(bridges) * w
    return 2 * total < len(revisions) * w * c
