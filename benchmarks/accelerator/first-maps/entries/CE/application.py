"""Read the channel lane for each file in a sound editor's import list."""

from operator import itemgetter


def label():
    return "Channel tags for mono and split stereo WAV clips"


def unique(seed, n):
    sources = (
        ("Door", "M"), ("Rain", "LR"), ("Lobby", "LR"),
        ("Paper", "M"), ("Steps", "M"), ("Wind", "LR"),
    )
    names = []
    take = 0
    while len(names) < n:
        reel, slot = divmod(take, 64)
        source, channels = sources[(seed + take) % len(sources)]
        stem = f"{source}_S{seed}_R{reel + 1:03d}_T{slot + 1:02d}"
        for channel in channels:
            names.append(f"{stem}.{channel}.wav")
        take += 1
    return tuple(names[:n])


def convert(item):
    # A single channel letter immediately precedes the four characters .wav.
    return item[-5]


def fast(items):
    return tuple(map(itemgetter(-5), items))
