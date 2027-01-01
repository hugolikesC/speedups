"""Count audible, accented and muted drum hits from sparse M, U, A and K commands."""


def solve(data, seed):
    muted = seed % 2
    accent = 0
    audible = 0
    strong = 0
    silent = 0
    for x in data:
        if x == 77:
            muted = 1
        elif x == 85:
            muted = 0
        elif x == 65:
            accent = 1
        elif x == 75:
            if muted:
                silent += 1
            else:
                audible += 1
                strong += accent
            accent = 0
    return audible, strong, silent


def control(data, seed):
    discard = bytes(range(256)).translate(None, b"MUAK")
    events = data.translate(None, discard)
    enabled = not seed % 2
    armed = False
    hits = accented = 0
    for event in events:
        if event == 75:
            if enabled:
                hits += 1
                accented += armed
            armed = False
        elif event == 65:
            armed = True
        else:
            enabled = event == 85
    return hits, accented, events.count(b"K") - hits
