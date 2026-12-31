"""Endpoint of a mirrored four-cue lighting chase."""


def solve(state, schedule, ticks):
    if not ticks:
        return state
    pan, tilt, pan_rate, tilt_rate, left, right = state
    first, second, third, _ = schedule
    longs = ticks // 2
    shorts = ticks - longs

    # The short cues alternate (+,+) and (-,-) relative to the initial
    # rates. The long cues alternate (-,+) and (+,-). Pairs cancel.
    s = first[0][2] if shorts & 1 else 0
    t = second[0][2] if longs & 1 else 0
    pan += (s - t) * pan_rate
    tilt += (s + t) * tilt_rate

    # Left opens on every short. Right opens on odd-numbered long
    # cues and even-numbered short cues, numbering each group from one.
    left += shorts * first[4][-1]
    right += ((longs + 1) // 2) * second[5][-1] + (shorts // 2) * third[5][-1]
    return (pan, tilt, -pan_rate if shorts & 1 else pan_rate,
            -tilt_rate if longs & 1 else tilt_rate, left, right)
