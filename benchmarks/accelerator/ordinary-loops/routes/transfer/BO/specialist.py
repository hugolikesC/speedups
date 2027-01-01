"""Calculate carousel drift using one complete pass over the media library."""


def total(n, first_slide, next_slide, offset_ms):
    """All slides play once before the first replay, in shuffled ID order.

    The successor list contains every ID except the first, plus the ID
    where replay starts. Its sum therefore identifies the first album
    even when it is also the first slide. Removing the welcome cards from
    the full pass gives the length and signed drift of every replay.
    """
    size = len(next_slide)
    slide = first_slide
    drift = 0
    if n >= size:
        drift = sum(offset_ms)
        n -= size
        if not n:
            return drift

        replay = sum(next_slide) + first_slide - size * (size - 1) // 2
        period = size
        replay_drift = drift
        while slide != replay:
            replay_drift -= offset_ms[slide]
            period -= 1
            slide = next_slide[slide]

        laps, n = divmod(n, period)
        drift += laps * replay_drift

    # Only a partial first pass or a partial replay remains.
    for _ in range(n):
        drift += offset_ms[slide]
        slide = next_slide[slide]
    return drift
