"""True means two or more of the first, middle and last fixture keys agree
across adjacent central frames. False means less agreement or missing data.
Changed goals or venue notices can invalidate cards despite matching keys."""


def group(payload):
    frames = payload[1]
    if len(frames) < 2:
        return False
    mid = len(frames) // 2
    a, b = frames[mid - 1][1], frames[mid][1]
    if not a or not b:
        return False
    return ((a[0] == b[0]) + (a[len(a) // 2] == b[len(b) // 2])
            + (a[-1] == b[-1])) >= 2
