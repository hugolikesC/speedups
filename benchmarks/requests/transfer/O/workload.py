"""An automatically ranked playlist with online and downloaded-only previews."""

from itertools import compress
from operator import itemgetter
from random import Random


_N = 96
# Inputs are columns. Completions begin at 0, followed by early skips,
# hidden flags, downloads, durations, titles, studio IDs and studio names.
_SKIP, _HIDDEN, _SAVED, _SECONDS = _N, 2 * _N, 3 * _N, 4 * _N
_TITLE, _CREDIT, _STUDIO = 5 * _N, 6 * _N, 7 * _N
_OFFLINE = _STUDIO + 16

# Questions begin with scores, visibility and captions indexed by track.
_VISIBLE, _CAPTION, _ORDER = _N, 2 * _N, 3 * _N
_LINE = _ORDER + 1
_TIME = _LINE + _N
_BLOCK = _TIME + _N
_SIZE = _BLOCK + _N // 8
_TOTAL, _HEADER = _SIZE + 1, _SIZE + 2


def _summary(count, seconds, first):
    minutes, sec = divmod(seconds, 60)
    noun = "track" if count == 1 else "tracks"
    return f"{count} {noun} · {minutes}:{sec:02d} · Starts with {first}"


def _compute(q, read, ask):
    if q < _VISIBLE:
        return 2 * read(q) - 3 * read(_SKIP + q)
    if q < _CAPTION:
        i = q - _VISIBLE
        if read(_HIDDEN + i):
            return 0
        return read(_SAVED + i) if read(_OFFLINE) else 1
    if q < _ORDER:
        i = q - _CAPTION
        title, credit = read(_TITLE + i), read(_CREDIT + i)
        return title if credit is None else title + " — " + read(_STUDIO + credit)
    if q == _ORDER:
        # Ascending IDs settle ties in the stable descending score sort.
        allowed = (i for i in range(_N) if ask(_VISIBLE + i))
        return bytes(sorted(allowed, key=ask, reverse=True))
    if q < _BLOCK:
        order = ask(_ORDER)
        label = q < _TIME
        pos = q - (_LINE if label else _TIME)
        if pos >= len(order):
            return None if label else 0
        i = order[pos]
        return ask(_CAPTION + i) if label else read(_SECONDS + i)
    if q < _SIZE:
        start = _TIME + 8 * (q - _BLOCK)
        return sum(ask(i) for i in range(start, start + 8))
    if q == _SIZE:
        return len(ask(_ORDER))
    if q == _TOTAL:
        return sum(ask(i) for i in range(_BLOCK, _SIZE))
    count = ask(_SIZE)
    return _summary(count, ask(_TOTAL), ask(_LINE)) if count else None


class _Playlist:
    """Materialize indexed track and position columns, then gather any page."""

    def __init__(self, initial, count):
        self.raw = list(initial)
        self.values = [None] * count
        self.seconds = self.raw[_SECONDS:_TITLE] + [0]
        # Defer the initial build until there is a question to answer.
        self.dirty = set(range(_N)) | {_OFFLINE, _STUDIO}

    def apply(self, edits, requests):
        raw, dirty = self.raw, self.dirty
        for i, x in edits.items():
            if type(raw[i]) is not type(x) or raw[i] != x:
                raw[i] = x
                dirty.add(i)
        if not requests:
            return ()
        if dirty:
            self._refresh()
            dirty.clear()
        if len(requests) == 1:
            return (self.values[requests[0]],)
        return itemgetter(*requests)(self.values)

    def _refresh(self):
        raw, out = self.raw, self.values
        offline = raw[_OFFLINE]
        rebuild_names = False
        for slot in self.dirty:
            i = slot % _N
            if slot < _HIDDEN:
                out[i] = 2 * raw[i] - 3 * raw[_SKIP + i]
            elif slot < _SECONDS:
                enabled = raw[_SAVED + i] if offline else 1
                out[_VISIBLE + i] = 0 if raw[_HIDDEN + i] else enabled
            elif slot < _TITLE:
                self.seconds[i] = raw[slot]
            elif slot < _OFFLINE:
                rebuild_names = True
        if _OFFLINE in self.dirty:
            out[_VISIBLE:_CAPTION] = [
                0 if raw[_HIDDEN + i] else (raw[_SAVED + i] if offline else 1)
                for i in range(_N)]
        if rebuild_names:
            labels = [title if credit is None else title + " — " + raw[_STUDIO + credit]
                      for title, credit in zip(raw[_TITLE:_CREDIT], raw[_CREDIT:_STUDIO])]
            out[_CAPTION:_ORDER] = labels
            self.labels = labels + [None]

        allowed = compress(range(_N), out[_VISIBLE:_CAPTION])
        order = sorted(allowed, key=out.__getitem__, reverse=True)
        length = len(order)
        out[_ORDER] = bytes(order)
        # Both columns have a spare entry for every position past the end.
        gather = itemgetter(*(order + [_N] * (_N - length)))
        out[_LINE:_TIME] = gather(self.labels)
        seconds = gather(self.seconds)
        out[_TIME:_BLOCK] = seconds
        out[_BLOCK:_SIZE] = [sum(seconds[i:i + 8]) for i in range(0, _N, 8)]
        out[_SIZE] = length
        out[_TOTAL] = sum(out[_BLOCK:_SIZE])
        out[_HEADER] = _summary(length, out[_TOTAL], out[_LINE]) if length else None


def special(initial, count, compute):
    return _Playlist(initial, count)


def _pick(rng, n):
    return int(rng.random() * n)


def _library(rng):
    moods = ("Amber", "Glass", "Quiet", "Lunar", "Paper", "Coral", "Night", "Winter",
             "Velvet", "Copper", "Distant", "Silver")
    images = ("Air", "Tide", "Circuit", "Echo", "Garden", "Bridge", "Orbit", "Lantern")
    raw = [30 + _pick(rng, 30) for _ in range(_N)]
    raw.extend(_pick(rng, 15) for _ in range(_N))
    raw.extend(int(_pick(rng, 8) == 0) for _ in range(_N))
    raw.extend(int(_pick(rng, 4) != 0) for _ in range(_N))
    raw.extend(85 + _pick(rng, 280) for _ in range(_N))
    raw.extend(f"{a} {b}" for a in moods for b in images)
    raw.extend(_pick(rng, 16) if i % 11 else None for i in range(_N))
    raw.extend(f"Studio {chr(65 + i)}" for i in range(16))
    raw.append(0)
    raw[_HIDDEN] = raw[_SAVED] = 1
    return tuple(raw)


def _page(rng, tick, raw):
    if tick % 17 in (1, 2):
        return ()  # sync while the editor is in the background
    if tick % 19 == 7:
        return (_HEADER,)
    # Choose the viewport and its focus from the current playable entries.
    visible = sum(not raw[_HIDDEN + i] and (not raw[_OFFLINE] or raw[_SAVED + i])
                  for i in range(_N))
    full = tick % 3 == 0 or tick == 4
    starts = 1 + max(0, visible - 24) // 8
    start, size = (0, _N) if full else (8 * _pick(rng, starts), 24)
    cells = tuple(base + i for i in range(start, start + size) for base in (_LINE, _TIME))
    blocks = () if full else tuple(_BLOCK + start // 8 + i for i in range(3))
    page = (_HEADER, _ORDER, _SIZE, _TOTAL) + cells + blocks
    if not visible:
        return page
    focus = start + _pick(rng, min(visible - start, size))
    return page + (_LINE + focus, _TIME + focus)


def cases(seed: int):
    rng = Random(seed)
    initial = _library(rng)
    raw = list(initial)
    # Import credit and listening history while track zero is hidden.
    opening = ({}, {_TITLE: "Amber Air (Live)"}, {_CREDIT: 3, 0: 90, _SKIP: 1},
               {_SECONDS: 260}, {_HIDDEN: 0})
    frames = []
    for tick in range(120):
        edits = {}
        if tick < len(opening):
            edits = opening[tick]
        elif tick % 29:
            for _ in range(3 + _pick(rng, 5)):
                key = _pick(rng, _N) + (_SKIP if _pick(rng, 3) == 0 else 0)
                edits[key] = edits.get(key, raw[key]) + 1 + _pick(rng, 5)
            saved = _SAVED + _pick(rng, _N)
            edits[saved] = 1 - raw[saved]
            if tick % 4 == 0:
                hidden = _HIDDEN + _pick(rng, _N)
                edits[hidden] = 1 - raw[hidden]
            if tick % 18 == 0:
                edits[_OFFLINE] = 1 - raw[_OFFLINE]
            if tick % 13 == 0:
                key = _SECONDS + _pick(rng, _N)
                edits[key] = raw[key] + 3
            if tick % 31 == 0:
                key = _STUDIO + _pick(rng, 16)
                edits[key] = raw[key] + " Sessions"
        for i, value in edits.items():
            raw[i] = value
        frames.append((edits, _page(rng, tick, raw)))
    return {"automatic-playlist": (initial, _HEADER + 1, _compute, frames)}
