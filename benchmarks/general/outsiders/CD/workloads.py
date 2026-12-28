"""Export a frame-by-frame opacity track from a motion graphics editor."""

from random import Random


def label():
    return (
        "Retiming title fades and holds across a short animation",
        "Touching up opacity with overlapping soft brush strokes",
    )


def _fade(lo, hi, keep, first, last):
    # Round the slope up so the final sample rounds down to last.
    intervals = hi - lo - 1
    slope = ((last - first) * 256 + intervals - 1) // intervals
    return lo, hi, keep, first * 256 - slope * lo, slope


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    # A prior opacity track at 24 frames per second. One title per shot.
    base = []
    shots = []
    for _ in range(8 + pick(3)):
        start = len(base)
        duration = 72 + pick(49)
        peak = 160 + pick(96)
        fade = 6 + pick(7)
        for t in range(duration):
            base.append(peak * min(fade, t, duration - 1 - t) // fade)
        shots.append((start, start + duration))
    initial = tuple(base)

    # Dim the imported titles. Replace timing on selected shots, then
    # reduce opacity locally where a foreground detail must remain visible.
    edits = [(0, len(initial), 192 + pick(49), 0, 0)]
    for lo, hi in shots:
        if pick(3):
            rise, fall = 6 + pick(13), 6 + pick(13)
            opacity = 140 + pick(116)
            edits.append(_fade(lo, lo + rise, 0, 0, opacity))
            edits.append((lo + rise, hi - fall, 0, opacity * 256, 0))
            edits.append(_fade(hi - fall, hi, 0, opacity, 0))

        if pick(2):
            left = lo + 20 + pick(hi - lo - 56)
            right = left + 12 + pick(6)
            edits.append((left, right, 112 + pick(89), 0, 0))

    # A separate fine editing session on the same recording. Each brush
    # drag deposits a series of short, overlapping, partially blended ramps.
    strokes = []
    for lo, hi in shots:
        cursor = lo + 12 + pick(hi - lo - 60)
        target = 40 + pick(201)
        for _ in range(6 + pick(5)):
            length = 6 + pick(6)
            keep = 144 + pick(97)
            strokes.append(_fade(cursor, cursor + length, keep,
                                 target - 12, target + 12))
            cursor += 1 + pick(4)
    return {
        "ordinary": ("paint", initial, tuple(edits)),
        "adverse": ("paint", initial, tuple(strokes)),
    }


def special(payload):
    """Replay in edit order, using slices for holds and a phase for ramps."""
    kind, initial, steps = payload
    if kind != "paint":
        raise ValueError("expected an opacity track")
    levels = list(initial)
    for lo, hi, keep, intercept, slope in steps:
        if keep == 256 or lo == hi:
            continue
        if not slope:
            shade = intercept >> 8
            if not keep:
                levels[lo:hi] = [shade] * (hi - lo)
            else:
                bias = (256 - keep) * shade + 128
                levels[lo:hi] = [(keep * x + bias) >> 8 for x in levels[lo:hi]]
        elif not keep:
            phases = range(intercept + lo * slope, intercept + hi * slope, slope)
            levels[lo:hi] = [phase >> 8 for phase in phases]
        else:
            phase = intercept + lo * slope
            weight = 256 - keep
            for i in range(lo, hi):
                levels[i] = (levels[i] * keep + (phase >> 8) * weight + 128) >> 8
                phase += slope
    return tuple(levels)
