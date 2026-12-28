"""True means the middle and final updates leave at least three quarters of
the board untouched on average. False means heavier edits or no frames.
Even a large update may preserve every priority if it only reroutes jobs.
"""


def group(payload):
    (initial, limit), frames = payload
    if not frames:
        return False
    edits = len(frames[len(frames) // 2]) + len(frames[-1])
    return 2 * edits <= len(initial)
