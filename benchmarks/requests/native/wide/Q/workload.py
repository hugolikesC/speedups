"""Rain gauge maps, local inspections and station failovers."""

from random import Random


# A site's primary and spare are N inputs apart. Consecutive groups of four
# form a quadtree, stored from fine to coarse within each report family.
_N = 8192
_P4 = _N
_P16 = _P4 + _N // 4
_P64 = _P16 + _N // 16
_P256 = _P64 + _N // 64
_T = _P256 + _N // 256 - _N
_COVER = _N + _T
_STATE = _COVER + _T
_TOTAL = _STATE + _T
_HEAVY = 80


def _tile(peak):
    if peak < _P16:
        return (peak - _P4) * 4, 4
    if peak < _P64:
        return (peak - _P16) * 16, 16
    if peak < _P256:
        return (peak - _P64) * 64, 64
    return (peak - _P256) * 256, 256


def _compute(q, read, ask):
    if q < _N:
        primary = read(q)
        return read(q + _N) if primary is None else primary
    if q < _COVER:
        # The four children of peak j begin at question 4 * (j - N).
        first = 4 * (q - _N)
        peak = None
        for child in range(first, first + 4):
            value = ask(child)
            if value is not None and (peak is None or value > peak):
                peak = value
        return peak
    if q < _STATE:
        first = 4 * (q - _COVER)
        if first < _N:
            return sum(ask(child) is not None for child in range(first, first + 4))
        first += _T
        return ask(first) + ask(first + 1) + ask(first + 2) + ask(first + 3)
    peak_id = q - 2 * _T
    high = ask(peak_id)
    if high is None:
        return "offline"
    if high >= _HEAVY:
        return "heavy"
    return "partial" if 4 * ask(q - _T) < 3 * _tile(peak_id)[1] else "normal"


def _page(start, width, states_only=False):
    # The zoomed view includes individual gauges. A regional map has tiles only.
    page = list(range(start, start + width)) if width == 64 else []
    for base, size in ((_P256, 256), (_P64, 64), (_P16, 16), (_P4, 4)):
        first = base + start // size
        for p in range(first, first + width // size):
            page.append(p + 2 * _T)
            if not states_only:
                page.extend((p, p + _T))
    return tuple(page)


def cases(seed: int):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    bands = [draw(100) for _ in range(_N // 64)]

    def sample(site):
        if draw(8) == 0:
            return None
        return max(0, bands[site // 64] + draw(19) - 9)

    initial = [sample(i % _N) for i in range(2 * _N)]
    for region in range(0, _N, 256):
        gap = region + 4 * draw(64)
        initial[gap:gap + 4] = initial[gap + _N:gap + _N + 4] = [None] * 4

    frames = []
    first = draw(_N // 256)
    for visit in range(_N // 256):
        region = (first + visit) * 256 % _N
        zoom = region + 64 * draw(4)
        changeover = visit % 8 == 3
        detail = _page(zoom, 64)
        strip = () if changeover else _page(region, 256, True)
        for phase, requests in enumerate((_page(region, 256), detail, strip, detail)):
            edits = {}
            for _ in range(24):
                index = draw(2 * _N)
                edits[index] = sample(index % _N)
            for _ in range(6):
                site = zoom + draw(64)
                edits[site] = sample(site)
            if phase == 0 and visit % 4 == 0:
                # A buffered regional telemetry upload.
                for site in range(region, region + 256):
                    edits[site] = sample(site)
            if changeover and phase == 1:
                for site in range(zoom, zoom + 64):
                    edits[site + _N] = sample(site)
            if changeover and phase == 2:
                # A primary relay goes offline while the display is idle.
                edits.update(dict.fromkeys(range(zoom, zoom + 64)))
            frames.append((edits, requests))
    return {"rain-gauge-map": (tuple(initial), _TOTAL, _compute, frames)}


# A numeric floor lets max ignore missing readings. A separate dirty marker
# distinguishes uncomputed tiles from valid, all-missing peaks.
_MISSING = -(10**18 + 1)
_DIRTY = ...


def _reduce(answers, live, q):
    peak = _N + (q - _N) % _T
    start, width = _tile(peak)
    chunk = answers[start:start + width]
    high = max(chunk)
    valid = width - chunk.count(_MISSING)
    answers[peak] = high if valid else None
    answers[peak + _T] = valid
    if not valid:
        state = "offline"
    elif high >= _HEAVY:
        state = "heavy"
    elif valid < width * 3 // 4:
        state = "partial"
    else:
        state = "normal"
    answers[peak + 2 * _T] = state
    live[start >> 8] += 1


class _Map:
    __slots__ = ("raw", "answers", "live")

    def __init__(self, initial, count):
        self.raw = list(initial)
        self.answers = [
            p if p is not None else s if s is not None else _MISSING
            for p, s in zip(initial, initial[_N:])
        ]
        self.answers.extend([_DIRTY] * (count - _N))
        self.live = [0] * (_N // 256)  # Number of cached tiles in each region.

    def apply(self, edits, requests):
        raw, answers, live = self.raw, self.answers, self.live
        for index, value in edits.items():
            raw[index] = value
            if index >= _N:
                site = index - _N
                if raw[site] is not None:
                    continue
            else:
                site = index
                if value is None:
                    value = raw[site + _N]
            value = _MISSING if value is None else value
            if value != answers[site]:
                answers[site] = value
                region = site >> 8
                if not live[region]:
                    continue
                # A coarser tile can be cached even if no child is cached.
                for peak in (
                    _P4 + (site >> 2), _P16 + (site >> 4),
                    _P64 + (site >> 6), _P256 + (site >> 8),
                ):
                    if answers[peak] is not _DIRTY:
                        answers[peak] = answers[peak + _T] = answers[peak + 2 * _T] = _DIRTY
                        live[region] -= 1

        out = []
        for q in requests:
            value = answers[q]
            if value is _DIRTY:
                _reduce(answers, live, q)
                value = answers[q]
            out.append(None if value is _MISSING else value)
        return tuple(out)


def special(initial, count, compute):
    return _Map(initial, count)
