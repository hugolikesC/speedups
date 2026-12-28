"""Prioritize television guide card placements for a layout review."""

from itertools import compress
from random import Random


_BASE = tuple(f"base_{ch}" for ch in range(32))
_LIVE = tuple(f"live_{ch}" for ch in range(32))
_SLOTS = tuple(f"slots_{ch}" for ch in range(32))
_SHARE = tuple(f"share_{slot}" for slot in range(8))
_MISSING = 255
_WINNERS = 8


def label():
    return "Television guide placement review"


def k():
    return _WINNERS


def score(item, read):
    """Estimate guide impressions for one channel and half-hour."""
    ch, slot = divmod(item, 8)
    if not read(_SLOTS[ch]) & (1 << slot):
        return 0
    if slot < 2:
        live = read(_LIVE[ch])
        if live < 0:
            audience = read(_BASE[ch])
        elif slot == 0:
            audience = live
        else:
            audience = (live + read(_BASE[ch]) + 1) // 2
    else:
        audience = read(_BASE[ch])
    return (audience * read(_SHARE[slot]) + 50) // 100


def post(value):
    """Round up to thousands of impressions, with a common top band."""
    return min(12, (value + 999) // 1000)


def _live_reading(base, draw):
    if draw(8) == 0:
        return -1
    return base * (65 + draw(76)) // 100


def _market(draw):
    values = {}
    for ch in range(32):
        base = (6500 if ch < 12 else 2000) + draw(12001)
        values[_BASE[ch]] = base
        values[_LIVE[ch]] = _live_reading(base, draw)
        values[_SLOTS[ch]] = sum(1 << s for s in range(8) if draw(8))
    for field in _SHARE:
        values[field] = 25 + draw(51)
    return values


def _panel(channel, count, start, length):
    # Rows are channels and columns are half-hours. Two layouts can
    # display the same listing with different available card widths.
    return tuple(8 * ch + s for ch in range(channel, channel + count)
                 for s in range(start, start + length))


def _ordinary(draw):
    current = _market(draw)
    initial = tuple(current.items())
    frames = []
    for frame in range(32):
        changes = {}
        if frame and draw(8):
            for ch in range(32):
                if draw(3 if ch < 12 else 24) == 0:
                    changes[_LIVE[ch]] = _live_reading(current[_BASE[ch]], draw)
                if draw(80) == 0:
                    changes[_SLOTS[ch]] = current[_SLOTS[ch]] ^ (1 << draw(8))
            if draw(5) == 0:
                changes[_SHARE[draw(8)]] = 25 + draw(51)
            if draw(6) == 0:
                changes[_BASE[draw(32)]] = 2000 + draw(16501)
            current.update(changes)

        view = draw(6)
        if view < 3:
            items = (_panel(0, 16, 0, 4) + _panel(8, 16, 0, 3) +
                     _panel(20, 12, 1, 2))
        elif view < 5:
            items = _panel(8, 20, 0, 5) + _panel(16, 16, 0, 4)
        else:
            items = _panel(0, 20, 2, 6) + _panel(12, 20, 3, 5)
        frames.append((tuple(changes.items()), items))
    return initial, tuple(frames)


def _adverse(draw):
    current = _market(draw)
    initial = tuple(current.items())
    frames = []
    for frame in range(32):
        changes = ()
        if frame:
            regional = _market(draw)
            changes = tuple((f, v) for f, v in regional.items() if current[f] != v)
            current = regional
        ch, slot = draw(9), draw(4)
        items = (_panel(ch, 16, slot, 4 + draw(2)) +
                 _panel(ch + 8, 16, slot + 1, 3 + draw(2)))
        frames.append((changes, items))
    return initial, tuple(frames)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    return {"ordinary": _ordinary(draw), "adverse": _adverse(draw)}


def _band(item, values):
    ch, slot = item >> 3, item & 7
    if not values[_SLOTS[ch]] & (1 << slot):
        return 0
    base = values[_BASE[ch]]
    if slot < 2:
        live = values[_LIVE[ch]]
        if live >= 0:
            base = live if slot == 0 else (base + live + 1) // 2
    # Fuse rounding to whole impressions with rounding up to thousands.
    band = (base * values[_SHARE[slot]] + 99950) // 100000
    return 12 if band > 12 else band


def _leaders(bands):
    result = []
    find = bands.find
    for band in range(12, -1, -1):
        pos = find(band)
        while pos >= 0:
            result.append(pos)
            if len(result) == _WINNERS:
                return tuple(result)
            pos = find(band, pos + 1)


def special(payload):
    initial, frames = payload
    values = dict(initial)
    # A channel occupies eight consecutive keys. A single share field
    # covers a column of 32 keys. Live counts affect only the first two.
    blank = bytes([_MISSING]) * 256
    near, row, column = blank[:2], blank[:8], blank[:32]
    invalidate = {}
    for ch in range(32):
        start = ch * 8
        region = (slice(start, start + 8), row)
        invalidate[_BASE[ch]] = invalidate[_SLOTS[ch]] = region
        invalidate[_LIVE[ch]] = (slice(start, start + 2), near)
    for slot in range(8):
        invalidate[_SHARE[slot]] = (slice(slot, 256, 8), column)

    is_missing = bytes(_MISSING) + b"\x01"
    cache = bytearray(256)
    out = []
    for changes, items in frames:
        requests = bytes(items)
        if not out or len(changes) >= 32:
            # A bulk feed can invalidate many of the same keys repeatedly.
            values.update(changes)
            cache[:] = blank
            needed = requests
        else:
            for field, value in changes:
                if values[field] != value:
                    values[field] = value
                    region, empty = invalidate[field]
                    cache[region] = empty
            bands = requests.translate(cache)
            if _MISSING not in bands:
                out.append(_leaders(bands))
                continue
            # Only stale requests enter the Python repair loop.
            needed = compress(requests, bands.translate(is_missing))

        for item in needed:
            if cache[item] == _MISSING:
                cache[item] = _band(item, values)
        out.append(_leaders(requests.translate(cache)))
    return tuple(out)
