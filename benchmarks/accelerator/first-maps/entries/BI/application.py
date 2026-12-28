"""Display sample-accurate cue markers on a drop-frame picture timeline."""


def label():
    return "Sound edit cue markers to drop-frame timecode"


def unique(seed, n):
    # One marker in each successive two-second window of a 48 kHz project.
    origin = (seed * 1_000_003) % 4_147_200_000
    return tuple(origin + i * 96_000 + (i * (seed + 7919 * i)) % 96_000
                 for i in range(n))


def convert(item):
    """Return the timecode of the video frame containing this sample."""
    frame = item * 30_000 // (48_000 * 1001)
    blocks, offset = divmod(frame, 17_982)
    # Add the skipped label numbers before decomposing at nominal 30 fps.
    skips = 18 * blocks + 2 * max(0, (offset - 2) // 1798)
    seconds, number = divmod(frame + skips, 30)
    minutes, second = divmod(seconds, 60)
    hour, minute = divmod(minutes, 60)
    return f"{hour % 24:02d}:{minute:02d}:{second:02d};{number:02d}"


def fast(items):
    """Split at actual minute boundaries and share formatted fields."""
    if not items:
        return ()
    if items[0] == items[-1] and items.count(items[0]) == len(items):
        return (convert(items[0]),) * len(items)

    labels = dict.fromkeys(items)
    if len(labels) < 16:
        for sample in labels:
            labels[sample] = convert(sample)
    else:
        pairs = tuple(a + b for a in "012345" for b in "0123456789")
        prefixes = {}
        for sample in labels:
            block, offset = divmod(sample * 5 // 8008, 17_982)
            minute = block * 10
            if offset >= 1800:
                # The first minute has two more frames than the other nine.
                extra, tick = divmod(offset - 2, 1798)
                minute += extra
                offset = tick + 2
            prefix = prefixes.get(minute)
            if prefix is None:
                hour, within = divmod(minute % 1440, 60)
                prefix = prefixes[minute] = f"{pairs[hour]}:{pairs[within]}:"
            second, number = divmod(offset, 30)
            labels[sample] = f"{prefix}{pairs[second]};{pairs[number]}"

    if len(labels) == len(items):
        return tuple(labels.values())
    return tuple(map(labels.__getitem__, items))
