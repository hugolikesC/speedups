"""Place imported sound editing markers on a project's sample grid."""

from math import gcd


def label():
    return "Position source markers on a sound project timeline"


def unique(seed, n):
    """Interleave cue lists from takes with different sync points and rates."""
    rates = (32000, 44100, 48000, 88200, 96000)
    project = (48000, 44100, 96000)[seed % 3]
    takes = 8 + seed % 17
    start = (seed * 125_017) % 80_000_000
    phase = start + seed // 80_000_000
    headers = []
    for take in range(min(takes, n)):
        rate = rates[(seed + 3 * take) % len(rates)]
        seconds, ms = divmod(start + take * 117_031, 1000)
        minutes, s = divmod(seconds, 60)
        h, m = divmod(minutes, 60)
        stamp = f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"
        headers.append((f"{stamp} {rate} {project} ", rate // 2))

    rows = []
    for i in range(n):
        cue, take = divmod(i, takes)
        prefix, width = headers[take]
        # One marker per half-second interval, beginning in the pre-roll.
        jitter = (phase + 4013 * take + 7199 * cue) % width
        offset = (cue - 2) * width + jitter
        rows.append(f"{prefix}{offset:+d}")
    return tuple(rows)


def convert(item):
    """Round the combined time once, with half samples going later."""
    stamp, src, dst, offset = item.split()
    h, m, sec = stamp.split(":")
    ms = (60 * int(h) + int(m)) * 60000 + int(sec.replace(".", ""))
    source = int(src)
    ticks = ms * source + 1000 * int(offset)
    return (ticks * int(dst) + 500 * source) // (1000 * source)


def fast(items):
    """Reuse a reduced integer conversion for each exact sync header."""
    if len(items) < 2:
        return tuple(map(convert, items))
    results = dict.fromkeys(items)
    if len(results) == 1:
        return (convert(items[0]),) * len(items)
    scales = {}
    for item in results:
        header, _, offset = item.rpartition(" ")
        scale = scales.get(header)
        if scale is None:
            stamp, src, dst = header.split()
            h, m, sec = stamp.split(":")
            ms = (60 * int(h) + int(m)) * 60000 + int(sec.replace(".", ""))
            source, project = int(src), int(dst)
            common = gcd(source, project)
            step, divisor = project // common, source // common
            bias = (ms * project + 500) * divisor // 1000
            scales[header] = bias, step, divisor
        else:
            bias, step, divisor = scale
        results[item] = (bias + step * int(offset)) // divisor

    if len(results) == len(items):
        return tuple(results.values())
    return tuple(map(results.__getitem__, items))
