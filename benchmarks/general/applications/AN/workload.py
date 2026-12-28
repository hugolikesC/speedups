"""Page statistics for successive snapshots of an OCR text archive."""

from random import Random


def scan(data):
    """Return completed count, blank count, peak size and page, head and tail."""
    parts = data.split(b"\f")
    tail = len(parts.pop())
    if not parts:
        return 0, 0, 0, 0, tail, tail
    lengths = list(map(len, parts))
    peak = max(lengths)
    return (len(parts), lengths.count(0), peak, lengths.index(peak) + 1,
            lengths[0], tail)


def merge(a, b):
    count, blanks, peak, page, head, tail = a
    more, empty, largest, number, first, last = b
    if not count:
        head += first
    if not more:
        return count, blanks, peak, page, head, tail + last

    # Only the first completed page of b can change at the join.
    joined = tail + first
    if tail and not first:
        empty -= 1
    if joined >= largest:
        largest, number = joined, 1
    if not count or largest > peak:
        peak, page = largest, count + number
    return count + more, blanks + empty, peak, page, head, last


class _Monitor:
    __slots__ = ("previous", "summary")

    def __init__(self):
        self.previous = b""
        self.summary = (0, 0, 0, 0, 0, 0)

    def apply(self, data):
        old = self.previous
        if data == old:
            return self.summary
        if old and data.startswith(old):
            count, blanks, peak, page, head, tail = self.summary
            search = len(old)
            start = search - tail
        else:
            count = blanks = peak = page = head = 0
            search = start = 0

        # Search only new bytes on append. The open page may have begun earlier.
        find = data.find
        while (end := find(12, search)) >= 0:
            size = end - start
            count += 1
            if count == 1:
                head = size
            if not size:
                blanks += 1
            if not page or size > peak:
                peak, page = size, count
            search = start = end + 1
        tail = len(data) - start
        self.previous = data
        self.summary = count, blanks, peak, page, head if count else tail, tail
        return self.summary


def special():
    return _Monitor()


def _page(rng, number):
    if number in (4, 16):
        return b"\f"  # Illustration plates initially have no extracted text.
    goods = ("Side table", "Armchair", "Writing desk", "Footstool", "Bookcase")
    finishes = ("Oak", "Maple", "Walnut", "Painted", "Beech")
    lines = [f"FURNITURE CATALOGUE     Page {number}\n"]
    for i in range(17 + int(rng.random() * 7)):
        item = goods[int(rng.random() * len(goods))]
        finish = finishes[int(rng.random() * len(finishes))]
        width = 40 + int(rng.random() * 90)
        depth = 30 + int(rng.random() * 50)
        lines.append(f"{number:02d}{i:02d}  {item:<16}  {finish:<10}  {width:3d} x {depth:3d} cm\n")
    return "".join(lines).encode("ascii") + b"\f"


def cases(seed):
    rng = Random(seed)
    archive = bytearray()
    snapshots = [b""]

    def poll():
        for _ in range(3 + int(rng.random() * 2)):
            snapshots.append(bytes(archive))

    # Restore the first ten pages, then poll between writes to the same file.
    for number in range(1, 11):
        if number == 4:
            plate = len(archive)
        archive.extend(_page(rng, number))
    poll()
    for number in range(11, 19):
        page = _page(rng, number)
        if number in (11, 14, 17):
            cut = 1 + int(rng.random() * (len(page) - 1))
            archive.extend(page[:cut])
            poll()
            page = page[cut:]
        archive.extend(page)
        poll()
        if number == 15:
            archive[plate:plate] = b"Plate IV. Details of turned legs.\n"
            poll()
    return {"OCR archive page lengths under repeated polling": tuple(snapshots)}
