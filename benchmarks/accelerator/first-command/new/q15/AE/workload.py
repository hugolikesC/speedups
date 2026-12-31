"""Cue positions and shutter time for a pair of mirrored moving lights."""


def generate(seed, ticks):
    """Select a motion preset independently of the requested cue count."""
    if not 0 <= ticks <= 10**15:
        raise ValueError("unsupported cue count")
    preset = 7919 * seed

    def choose(options):
        nonlocal preset
        preset, index = divmod(preset, len(options))
        return options[index]

    short = choose((8, 10, 12, 14))
    long = choose((16, 18, 20, 22, 24))
    state = (
        choose((-32000, -36000, -28000, -40000)),
        choose((18000, 24000, 30000)),
        choose((250, 400, 550, 700)),
        choose((125, 200, 275, 350)),
        choose((4000, 8000, 12000, 16000, 20000)),
        choose((1280, 2560, 5120, 10240)),
    )

    def cue(frames, pan_sign, tilt_sign, left_ms, right_ms):
        return (
            (1, 0, frames, 0, 0, 0, 0),
            (0, 1, 0, frames, 0, 0, 0),
            (0, 0, pan_sign, 0, 0, 0, 0),
            (0, 0, 0, tilt_sign, 0, 0, 0),
            (0, 0, 0, 0, 1, 0, left_ms),
            (0, 0, 0, 0, 0, 1, right_ms),
        )

    # One frame lasts 40 ms. The last leg repositions both lights in darkness.
    schedule = (
        cue(short, -1, 1, 40 * short, 0),
        cue(long, 1, -1, 0, 40 * long),
        cue(short, -1, 1, 40 * short, 40 * short),
        cue(long, 1, -1, 0, 0),
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    pan, tilt, pan_rate, tilt_rate, left, right = state
    cues = tuple((s[0][2], s[2][2], s[3][3], s[4][-1], s[5][-1]) for s in schedule)
    count = len(cues)
    cursor = 0
    for _ in range(ticks):
        frames, pan_sign, tilt_sign, left_ms, right_ms = cues[cursor]
        pan += frames * pan_rate
        tilt += frames * tilt_rate
        pan_rate *= pan_sign
        tilt_rate *= tilt_sign
        left += left_ms
        right += right_ms
        cursor += 1
        if cursor == count:
            cursor = 0
    return pan, tilt, pan_rate, tilt_rate, left, right
