"""True when the middle and final refreshes edit under a quarter of the
proofs on average. False means broader edits or no refreshes. A single
shared back design can still affect most jobs in a sparse refresh.
"""


def group(payload):
    (proofs, jobs, k), frames = payload
    if not frames:
        return False
    middle = (len(frames) - 1) // 2
    edits = len(frames[middle]) + len(frames[-1])
    return 2 * edits < len(proofs)
