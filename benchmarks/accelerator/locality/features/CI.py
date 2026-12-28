"""True marks an empty feed or batches that touch at most 10% of fixtures
on average at the three quartiles. False marks broader updates. Large batches
can overstate ranking work when they repeat unchanged bookings.
"""


def group(payload):
    (_, opening), frames = payload
    n = len(frames)
    if not n:
        return True
    edits = len(frames[n // 4]) + len(frames[n // 2]) + len(frames[3 * n // 4])
    return 10 * edits <= 3 * len(opening)
