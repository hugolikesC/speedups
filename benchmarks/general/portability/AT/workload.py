"""Locate the first catalog photo in a corrected whole second."""

from random import Random


def project(row):
    return row[1] * 86400 + (row[2] + row[3]) // 1000


def special(rows, requests):
    """Build the first-occurrence index for this batch of cue lookups."""
    first = {}
    remember = first.setdefault
    for index, row in enumerate(rows):
        remember(row[1] * 86400 + (row[2] + row[3]) // 1000, index)
    lookup = first.get
    return tuple(lookup(t, -1) for t in requests)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def photo(camera, time_ms, bias, settings):
        # The camera runs bias milliseconds ahead of the reference clock.
        day, clock = divmod(time_ms + bias, 86400000)
        return (camera, day, clock, -bias) + settings

    def exposure():
        return (100 << draw(4), (28, 40, 56, 80)[draw(4)],
                (1000, 2000, 4000, 8000)[draw(4)], (35, 50, 85)[draw(3)])

    # A trigger log supplies cues independently of the camera clock.
    bursts = []
    cue = -60 - draw(30)
    cues = [cue - 1]
    for take in range(24 + draw(5)):
        if take % 7 == 0:
            bias = draw(5001) - 2500
        settings = exposure()
        start = 1000 * cue + 50 + draw(250)
        period = 85 + draw(66)
        for frame in range(24 + draw(19)):
            bursts.append(photo(1, start + frame * period, bias, settings))
        cues.append(cue)
        if take % 5 == 4:
            cues.append(cue + 1)
        cue += 10 + draw(16)
    cues.extend((cues[2], cues[1]))

    # Two synchronized interval cameras overlap during a handover. The
    # later card imports first. A reviewer scrubs the older footage by second.
    interval = 2 + draw(4)
    count = 270 + draw(81)
    origin = -180 - draw(60)
    handover = origin + (count - 32 - draw(24)) * interval
    cards = []
    for camera, start in ((2, handover), (1, origin)):
        lag = 50 + draw(400)
        for frame in range(count):
            if frame % 80 == 0:
                bias = draw(6001) - 3000
                settings = exposure()
            time_ms = 1000 * (start + frame * interval) + lag + draw(40)
            cards.append(photo(camera, time_ms, bias, settings))
    left = origin + interval * (25 + draw(70))
    scrub = tuple(range(left, left + 60 + draw(20))) + (handover, left)

    return {"ordinary": (tuple(bursts), tuple(cues)),
            "adverse": (tuple(cards), scrub)}
