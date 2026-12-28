"""Estimate uncompressed audio payloads from a sound editor's export cues."""


def label():
    return "PCM export sizes from sound editing cue names"


def unique(seed, n):
    formats = (
        b"048000x2x24", b"044100x2x16", b"048000x1x24", b"096000x2x32",
        b"048000x6x24", b"022050x1x16", b"192000x2x24", b"088200x2x24",
    )

    def stamp(ms):
        seconds, millis = divmod(ms, 1000)
        minutes, seconds = divmod(seconds, 60)
        hours, minutes = divmod(minutes, 60)
        return b"%02d_%02d_%02d_%03d" % (hours, minutes, seconds, millis)

    cues = []
    for i in range(n):
        # An odd step modulo a power of two gives distinct start times.
        start = (6151 * seed + 13007 * i) % (1 << 23)
        duration = 50 + (157 * seed + 31 * i * (i + 77)) % 17000
        if (seed + i) % 13 == 0:
            duration *= 60
        header = formats[(seed + i // 3) % len(formats)]
        cues.append(header + b"@" + stamp(start) + b"-" + stamp(start + duration))
    return tuple(cues)


def convert(item):
    """Return bytes for all sample frames whose start times fall inside the cue."""
    header, window = item.split(b"@")
    rate, channels, bits = map(int, header.split(b"x"))
    start, stop = window.split(b"-")
    h, m, s, ms = map(int, start.split(b"_"))
    start_ms = ((h * 60 + m) * 60 + s) * 1000 + ms
    h, m, s, ms = map(int, stop.split(b"_"))
    stop_ms = ((h * 60 + m) * 60 + s) * 1000 + ms
    first = (start_ms * rate + 999) // 1000
    limit = (stop_ms * rate + 999) // 1000
    return (limit - first) * channels * (bits // 8)


def fast(items):
    if len(items) < 2:
        return tuple(map(convert, items))
    formats = {}
    sizes = dict.fromkeys(items)
    for item in sizes:
        header = item[:11]
        plan = formats.get(header)
        if plan is None:
            rate, channels, bits = map(int, header.split(b"x"))
            stride = channels * (bits // 8)
            per_ms = 0 if rate % 1000 else (rate // 1000) * stride
            formats[header] = plan = rate, stride, per_ms
        rate, stride, per_ms = plan

        # int accepts the underscore in SS_mmm as a decimal digit separator.
        # Shift both endpoints by the same whole number of minutes.
        start = int(item[18:24])
        stop = int(item[31:])
        if item[12:17] != item[25:30]:
            stop += 60000 * (int(item[28:30]) - int(item[15:17]))
            if item[12:14] != item[25:27]:
                stop += 3600000 * (int(item[25:27]) - int(item[12:14]))

        if per_ms:
            sizes[item] = (stop - start) * per_ms
        else:
            first = (start * rate + 999) // 1000
            limit = (stop * rate + 999) // 1000
            sizes[item] = (limit - first) * stride

    if len(sizes) == len(items):
        return tuple(sizes.values())
    if len(sizes) == 1:
        return (sizes[items[0]],) * len(items)
    return tuple(map(sizes.__getitem__, items))
