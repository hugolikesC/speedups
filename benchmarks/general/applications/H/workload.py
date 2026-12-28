"""Review totals over complete byte snapshots of a photo catalogue."""

from random import Random


_NAME = "Photo catalogue review totals"
_PAGE = 4096


def _tally(data, start, stop):
    # A page owns matches by starting position. Four-byte fields may
    # finish up to three bytes beyond the end of the page.
    edge = stop + 3
    return (data.count(b"\n", start, stop),
            data.count(b"\tF=P", start, edge),
            data.count(b"\tF=R", start, edge),
            data.count(b"\tR=5", start, edge),
            data.count(b"\tE=Y", start, edge))


def scan(data):
    """Return the five counters and enough context for an adjacent fragment."""
    return _tally(data, 0, len(data)), data[:3], data[-3:]


def merge(a, b):
    """Combine summaries of consecutive byte strings in their original order."""
    (lines, picks, rejects, stars, edits), head, tail = a
    (more, p, r, s, e), first, last = b
    seam = tail + first
    counts = (lines + more,
              picks + p + seam.count(b"\tF=P"),
              rejects + r + seam.count(b"\tF=R"),
              stars + s + seam.count(b"\tR=5"),
              edits + e + seam.count(b"\tE=Y"))
    return counts, (head + first)[:3], (tail + last)[-3:]


class _Review:
    def __init__(self):
        self.previous = b""
        self.pages = []
        self.answer = scan(b"")

    def apply(self, data):
        old = self.previous
        if old == data:
            return self.answer

        n = len(data)
        if n <= _PAGE:
            self.pages = []
            answer = scan(data)
        else:
            view = memoryview(data)
            same_size = n == len(old)
            common = min(n, len(old))
            pages = []
            for i, lo in enumerate(range(0, n, _PAGE)):
                hi = lo + _PAGE
                # An equal prefix alone cannot prove equality after truncation.
                if ((same_size or hi+3 <= common)
                        and old.startswith(view[lo:hi+3], lo)):
                    pages.append(self.pages[i])
                else:
                    pages.append(_tally(data, lo, hi))
            self.pages = pages
            answer = tuple(map(sum, zip(*pages))), data[:3], data[-3:]
        self.previous = data
        self.answer = answer
        return answer


def special():
    """Create an independent dashboard. Its only input is the next snapshot."""
    return _Review()


def _export(photos):
    return b"".join(f"{name}\tR={rating}\tF={flag}\tE={edit}\n".encode("ascii")
                    for name, rating, flag, edit in photos)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    formats = ("JPG", "RAW", "TIF", "HEIC")
    shapes = ("6000x4000", "4000x6000", "4032x3024", "3840x2160", "3024x4032")
    photos = []
    for i in range(1000 + draw(201)):
        name = f"IMG_{i+1:05d}.{formats[draw(4)]}\t{shapes[draw(5)]}"
        rating = 1 + draw(5) if draw(10) < 4 else 0
        flag = "UUUUUPPR"[draw(8)]
        edit = "Y" if draw(5) == 0 else "N"
        photos.append([name, rating, flag, edit])

    # An empty panel, the loaded album, then short batches of neighbouring edits.
    snapshots = [b"", _export(photos)]
    for _ in range(22):
        count = 1 + draw(3)
        first = draw(len(photos) - count + 1)
        field = 1 + draw(3)
        value = (1 + draw(5), "PRU"[draw(3)], "Y")[field-1]
        for i in range(first, first + count):
            photos[i][field] = value
        snapshots.append(_export(photos))
    return {_NAME: tuple(snapshots)}
