"""True means most sampled updates keep the same packet order with fewer
than one edit per two requests. False suggests less reuse. One change to
a shared room can still affect several pickup windows.
"""


def group(payload):
    frames = payload[1]
    n = len(frames)
    if n < 2:
        return False
    stable = 0
    for i in (1, n // 2, n - 1):
        edits, requests = frames[i]
        if 2 * len(edits) < len(requests) and requests == frames[i - 1][1]:
            stable += 1
    return stable >= 2
