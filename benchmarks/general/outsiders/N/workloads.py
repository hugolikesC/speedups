"""Attribute the starts of units on a continuous packing line to the night crew."""

from random import Random


def cases(seed):
    draw = Random(seed).random
    day = 24 * 3600
    clock = (day, int(day * draw()))
    opening, width = 22 * 3600, 8 * 3600

    # Standard orders come in cases of twelve. Custom orders are smaller
    # than a case and require a longer cycle for each unit.
    standard = tuple((12 * (20 + int(81 * draw())), 30 + int(121 * draw()),
                      opening, width) for _ in range(16))
    custom = tuple((1 + int(11 * draw()), 900 + int(1801 * draw()),
                    opening, width) for _ in range(96))
    return {"ordinary": ("shutter", clock, standard),
            "adverse": ("shutter", clock, custom)}


def label():
    return ("Night shift unit starts on a line filling standard case orders",
            "Night shift unit starts on a line filling small custom orders")


def special(payload):
    """Count starts in each shift interval, carrying the clock between lots."""
    _, (day, phase), lots = payload
    reports = []
    for count, spacing, opening, width in lots:
        step = spacing % day
        offset = (phase - opening) % day
        phase = (phase + count * step) % day
        if not count or not width:
            hits = 0
        elif width == day:
            hits = count
        else:
            # Work in seconds relative to this lot's first start. The shift
            # that opened most recently ends just before 'close'.
            last = (count - 1) * step
            close = width - offset
            if close <= 0:
                hits = 0
            elif close > last:
                hits = count
            else:
                hits = 1 + (close - 1) // step

            # Later shifts start strictly after zero. If step is zero the
            # initial decision already covered every start and this loop skips.
            start = day - offset
            while start <= last:
                end = min(last, start + width - 1)
                hits += end // step - (start - 1) // step
                start += day
        reports.append((hits, phase))
    return tuple(reports)
