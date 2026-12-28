"""Import whole-frame cue markers into a sound editor's sample timeline."""

from functools import cache


def label():
    return "Cue timecodes to sound project sample positions"


def unique(seed, n):
    fps = (24, 25, 30)[(seed - 1) % 3]
    rate = (44100, 48000, 96000)[(seed - 1 + (seed - 1) // 3) % 3]
    start = (seed * 379) % 43200
    markers = []
    for i in range(n):
        # Pick one frame inside each successive three-second window.
        phase = ((seed + i) * (2 * i + 101)) % 65521
        offset, frame = divmod(phase % (3 * fps), fps)
        minutes, second = divmod(start + 3 * i + offset, 60)
        hour, minute = divmod(minutes, 60)
        markers.append(f"{hour:02}:{minute:02}:{second:02}:{frame:02}@{fps}/{rate}")
    return tuple(markers)


def convert(item):
    stamp, clocks = item.split("@")
    hour, minute, second, frame = map(int, stamp.split(":"))
    fps, rate = map(int, clocks.split("/"))
    elapsed = ((hour * 60 + minute) * 60 + second) * fps + frame
    return (elapsed * rate + fps // 2) // fps


def fast(items):
    n = len(items)
    if not n:
        return ()
    probe = items[n // 2]
    copies = items.count(probe)
    if copies == n:
        return (convert(probe),) * n
    if n < 8:
        return tuple(map(convert, items))

    minutes = {}
    fractions = {}

    def position(item):
        prefix = item[:5]
        start = minutes.get(prefix)
        if start is None:
            start = minutes[prefix] = int(prefix[:2]) * 3600 + int(prefix[3:]) * 60

        # Include both clocks in the key so clips from different projects mix.
        suffix = item[9:]
        pair = fractions.get(suffix)
        if pair is None:
            frame = int(suffix[:2])
            fps = int(suffix[3:5])
            rate = int(suffix[6:])
            pair = fractions[suffix] = rate, (frame * rate + fps // 2) // fps
        rate, offset = pair
        return (start + int(item[6:8])) * rate + offset

    if copies > 1:
        position = cache(position)
    return tuple(map(position, items))
