"""Compare the first, middle and last scene cards across one central revision.
True means a majority of sampled cards repeat exactly. False means fewer
matches or no revision. One early change can still delay every later scene.
"""


def group(payload):
    if len(payload) < 2:
        return False
    mid = len(payload) // 2
    old, new = payload[mid - 1], payload[mid]
    if len(old) < 3:
        return old == new
    i = len(old) // 2
    return (old[0] == new[0]) + (old[i] == new[i]) + (old[-1] == new[-1]) >= 2
