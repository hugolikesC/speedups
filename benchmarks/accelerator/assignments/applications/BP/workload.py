"""Track source and displayed frame-end markers on an audio timeline."""

from random import Random


NAMES = ("screen_in", "screen_out", "cue_sample", "ideal_sample", "offset")
SOURCE = (
    "screen_in, screen_out = screen_out, screen_in + 5\n"
    "cue_sample += 800 * (screen_out - screen_in)\n"
    "ideal_sample += 2000\n"
    "offset = cue_sample - ideal_sample"
)


def generate(seed):
    """Choose a clip origin, a display cadence and a frame in its first ten seconds."""
    rng = Random(0 if seed is None else seed)
    audio_origin = rng.randrange(480001)
    display_origin = rng.randrange(181)
    first_hold = rng.choice((2, 3))
    frame = rng.randrange(240)
    pair, second = divmod(frame, 2)
    screen_in = display_origin + 5 * pair + second * first_hold
    screen_out = display_origin + 5 * pair + (5 if second else first_hold)
    cue_sample = audio_origin + 800 * (screen_out - display_origin)
    ideal_sample = audio_origin + 2000 * (frame + 1)
    offset = cue_sample - ideal_sample
    return screen_in, screen_out, cue_sample, ideal_sample, offset


def direct(state, ticks):
    screen_in, screen_out, cue_sample, ideal_sample, offset = state
    for _ in range(ticks):
        screen_in, screen_out = screen_out, screen_in + 5
        cue_sample += 800 * (screen_out - screen_in)
        ideal_sample += 2000
        offset = cue_sample - ideal_sample
    return screen_in, screen_out, cue_sample, ideal_sample, offset
