"""Score time code corrections for a 24 fps master and its editing proxy.

A review tool samples both tracks at 50 Hz. When they name different
frames, the editor snaps that review point back to the start of the
current master frame. Sum the squared shifts in units of (1/1200 s)**2
over n review points. Frame numbers are relative to the cut, so the
proxy can still show a frame from the preceding shot at sample zero.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # The master clock has 1200 ticks per second. The proxy advances
    # by a rounded number of 48-bit fractional frame units per sample.
    step = 24
    frame = 50
    scale = 1 << 48
    offset = rng.randrange(frame)
    lag = rng.randint(31, 34)
    params = {
        "n": n,
        "step": step,
        "frame": frame,
        "offset": offset,
        "scale": scale,
        "stride": (step * scale + frame // 2) // frame,
        "phase": ((offset - lag) * scale) // frame,
    }
    # The proxy starts 0.62 to 0.68 frames behind. Rounding its stride
    # gains less than 0.43 frames even over 10**15 samples. The master
    # visits 25 phases in each 25 samples, crossing in and out of sync.
    source = (
        "sum((((step * x) + offset) - (frame * (((step * x) + offset) // frame)))**2 "
        "for x in range(n) if ((((step * x) + offset) // frame) != "
        "(((stride * x) + phase) // scale)))"
    )
    return source, params


def direct(params):
    n = params["n"]
    step = params["step"]
    frame = params["frame"]
    offset = params["offset"]
    stride = params["stride"]
    phase = params["phase"]
    scale = params["scale"]
    total = 0
    for x in range(n):
        timestamp = step * x + offset
        master = timestamp // frame
        proxy = (stride * x + phase) // scale
        if master != proxy:
            shift = timestamp - frame * master
            total += shift * shift
    return total
