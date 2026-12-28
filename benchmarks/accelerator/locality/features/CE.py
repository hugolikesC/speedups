"""True means the first three revisions after setup replace fewer than half
the editable graph inputs on average. False covers broader edits or no
revisions. A single venue limit can still affect many games.
"""


def group(payload):
    (_, _, _, limits, bookings, _, scores), frames = payload
    fields = len(limits) + 2 * (len(bookings) + len(scores))
    sample = frames[1:4]
    edits = 0
    for revised, moved, scored in sample:
        edits += len(revised) + 2 * (len(moved) + len(scored))
    return 2 * edits < len(sample) * fields
