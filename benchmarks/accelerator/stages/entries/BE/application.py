"""Sortable timecodes for a video editor's marker list."""

_FRAMES_PER_DAY = 2_160_000
_FRAMES_PER_MINUTE = 1_500
_FPS = 25


def label():
    return "Sortable 25 fps timecodes for video markers"


def make(seed, n, k):
    """Export seven frame digits, a comma and a unique reel-marker ID."""
    if not n:
        return ()
    first = (seed * 9001) % _FRAMES_PER_DAY
    step = 25 + seed % 100
    return tuple(
        b"%07d,R%010d-M%04d" % (
            (first + (i % k) * step) % _FRAMES_PER_DAY, seed, i + 1
        )
        for i in range(n)
    )


def prepare(item):
    return int(item[:7])


def finish(value):
    seconds, frame = divmod(value, _FPS)
    minutes, second = divmod(seconds, 60)
    hour, minute = divmod(minutes, 60)
    return "%02d:%02d:%02d:%02d" % (hour, minute, second, frame)


def fast(items):
    # The canonical seven digits identify a frame even before parsing.
    labels = {}
    prefixes = {}
    suffixes = {}
    result = []
    for item in items:
        digits = item[:7]
        text = labels.get(digits)
        if text is None:
            minutes, offset = divmod(int(digits), _FRAMES_PER_MINUTE)
            prefix = prefixes.get(minutes)
            if prefix is None:
                prefix = "%02d:%02d:" % divmod(minutes, 60)
                prefixes[minutes] = prefix
            suffix = suffixes.get(offset)
            if suffix is None:
                suffix = "%02d:%02d" % divmod(offset, _FPS)
                suffixes[offset] = suffix
            text = prefix + suffix
            labels[digits] = text
        result.append(text)
    return tuple(result)
