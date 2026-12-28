"""Online byte-valued views over an editable sequence of records."""

from random import Random


def _words(line):
    return len(line.split())


def _letters(line):
    return len(line.replace(b" ", b""))


def _views(kind):
    if kind == "copy":
        return _words, _letters
    if kind == "levels":
        return min, max
    if kind == "bitmap":
        return int.bit_count, int.bit_length
    raise ValueError(kind)


def direct(payload):
    kind, initial, requests = payload
    views = _views(kind)
    rows = list(initial)
    replies = []
    for mode, edits, lo, hi in requests:
        for start, patch in edits:
            rows[start:start + len(patch)] = patch
        replies.append(bytes(map(views[mode], rows[lo:hi])))
    return tuple(replies)


_PAGE = 32


def strong(payload):
    """Memoize aligned pages by view. Join hot pages without a row loop."""
    kind, initial, requests = payload
    views = _views(kind)
    rows = list(initial)
    count = (len(rows) + _PAGE - 1) // _PAGE
    banks = {}
    replies = []
    for mode, edits, lo, hi in requests:
        for start, patch in edits:
            if patch:
                stop = start + len(patch)
                rows[start:stop] = patch
                left = start // _PAGE
                right = (stop - 1) // _PAGE + 1
                clear = [None] * (right - left)
                for bank in banks.values():
                    bank[left:right] = clear
        if hi == lo:
            replies.append(b"")
            continue
        bank = banks.get(mode)
        if bank is None:
            bank = banks[mode] = [None] * count
        first = lo // _PAGE
        last = (hi - 1) // _PAGE + 1
        pages = bank[first:last]
        if None in pages:
            fn = views[mode]
            for k, page in enumerate(pages):
                if page is None:
                    index = first + k
                    start = index * _PAGE
                    bank[index] = pages[k] = bytes(map(fn, rows[start:start + _PAGE]))
        offset = lo % _PAGE
        replies.append(b"".join(pages)[offset:offset + hi - lo])
    return tuple(replies)


def optimized(payload):
    """Locate maximal dirty runs in the requested interval and map each once."""
    kind, initial, requests = payload
    views = _views(kind)
    rows = list(initial)
    n = len(rows)
    banks = {}
    replies = []
    for mode, edits, lo, hi in requests:
        for start, patch in edits:
            stop = start + len(patch)
            rows[start:stop] = patch
            marks = b"\1" * len(patch)
            for _, dirty in banks.values():
                dirty[start:stop] = marks
        if hi == lo:
            replies.append(b"")
            continue
        entry = banks.get(mode)
        if entry is None:
            entry = banks[mode] = bytearray(n), bytearray(b"\1") * n
        data, dirty = entry
        fn = views[mode]
        first = dirty.find(1, lo, hi)
        while first != -1:
            end = dirty.find(0, first + 1, hi)
            if end == -1:
                end = hi
            if end == first + 1:
                data[first] = fn(rows[first])
                dirty[first] = 0
            else:
                data[first:end] = bytes(map(fn, rows[first:end]))
                dirty[first:end] = b"\0" * (end - first)
            if end == hi:
                break
            first = dirty.find(1, end + 1, hi)
        replies.append(bytes(data[lo:hi]))
    return tuple(replies)


def label():
    return ("Copy desk: word or letter counts for visible lines",
            "Sensor chart: low or high reading per time bucket",
            "Bitmap editor: ink count or right edge per scanline",
            "Bitmap preview with full frame replacement on every request")


def _record(kind, rng):
    if kind == "copy":
        lexicon = (b"oak", b"ash", b"river", b"west", b"road", b"new", b"park", b"walk")
        return b" ".join(lexicon[int(8 * rng.random())]
                         for _ in range(3 + int(7 * rng.random())))
    if kind == "levels":
        return bytes(int(256 * rng.random()) for _ in range(12))
    bits = (int(rng.random() * (1 << 48)) << 48) | int(rng.random() * (1 << 48))
    return bits >> int(40 * rng.random())


def _job(kind, rng, n, steps, replace=False):
    initial = tuple(_record(kind, rng) for _ in range(n))
    requests = []
    for step in range(steps):
        mode = int(2 * rng.random())
        if replace:
            edits = ((0, tuple(_record(kind, rng) for _ in range(n))),)
            lo, hi = 0, n
        else:
            size = n // 4 + int(rng.random() * (3 * n // 4 + 1))
            lo = int((n - size + 1) * rng.random())
            hi = lo + size
            patches = []
            for _ in range(int(3 * rng.random())):
                width = 1 + int(3 * rng.random())
                start = int((n - width + 1) * rng.random())
                patch = tuple(_record(kind, rng) for _ in range(width))
                patches.append((start, patch))
            edits = tuple(patches)
        requests.append((mode, edits, lo, hi))
    return kind, initial, tuple(requests)


def cases(seed):
    rng = Random(seed)
    return {"first": _job("copy", rng, 384, 36),
            "second": _job("levels", rng, 768, 48),
            "third": _job("bitmap", rng, 1024, 52),
            "adverse": _job("bitmap", rng, 192, 28, replace=True)}
