"""Maximum unwrapped line length in a changing harbor log."""

from random import Random


def scan(data):
    lines = data.split(b"\n")
    return len(lines[0]), len(lines[-1]), max(map(len, lines)), len(lines) > 1


def merge(left, right):
    head, tail, width, lf = left
    head2, tail2, width2, lf2 = right
    return (
        head if lf else head + head2,
        tail2 if lf2 else tail + tail2,
        max(width, width2, tail + head2),
        lf or lf2,
    )


# Each block starts on a line boundary. Only the final one may be short
# or lack a terminating LF.
_BLOCK = 4096


def _width(block):
    start = best = 0
    size = len(block)
    find = block.find
    while size - start > best:
        stop = find(b"\n", start)
        if stop == -1:
            return size - start
        if stop - start > best:
            best = stop - start
        start = stop + 1
    return best


class _LineIndex:
    def __init__(self):
        self.blocks = []

    def apply(self, data):
        first = data.find(b"\n")
        if first == -1:
            self.blocks = []
            n = len(data)
            return n, n, n, False

        old = self.blocks
        left, right = 0, len(old)
        lo, hi = 0, len(data)
        # The old final block may be extended by an append.
        while left < right - 1 and data.startswith(old[left][0], lo):
            lo += len(old[left][0])
            left += 1

        while right > left:
            block = old[right - 1][0]
            start = hi - len(block)
            # A matching suffix could now be part of a longer first line.
            if start < lo or (start and data[start - 1] != 10):
                break
            if not data.endswith(block, lo, hi):
                break
            hi = start
            right -= 1

        # Avoid accumulating tiny interior blocks after repeated insertions.
        if 0 < hi - lo < _BLOCK and right < len(old):
            hi += len(old[right][0])
            right += 1

        blocks = old[:left]
        while lo < hi:
            # Leave room for one more full block, or take the whole gap.
            cut = -1
            if hi - lo >= 2 * _BLOCK:
                cut = data.find(b"\n", lo + _BLOCK - 1, hi - _BLOCK)
            end = hi if cut == -1 else cut + 1
            block = data[lo:end]
            blocks.append((block, _width(block)))
            lo = end
        blocks.extend(old[right:])
        self.blocks = blocks
        last = len(data) - data.rfind(b"\n") - 1
        return first, last, max(width for _, width in blocks), True


def special(scan, merge):
    """Use the known line semantics directly, without invoking callbacks."""
    return _LineIndex()


_WHO = (
    b"The crew", b"A deckhand", b"The pilot", b"The night watch",
    b"Two surveyors", b"The dockmaster", b"Our guide", b"A mechanic",
)
_WHAT = (
    b"checked the ropes", b"cleared the steps", b"noted a loose board",
    b"counted the boats", b"reported a broken lamp", b"photographed a seal",
    b"found a coil of wire", b"measured the depth", b"inspected the rail",
    b"spotted a floating crate", b"watched a tug turn", b"met the relief crew",
)
_WHERE = (
    b"at the east pier", b"near the fish market", b"by the old ferry slip",
    b"at the fuel dock", b"along the quay", b"near the lock gates",
    b"at the south wharf", b"beside the boathouse", b"by the stone steps",
)
_WHEN = (
    b"before dawn", b"after lunch", b"while the tide fell", b"as the ferry left",
    b"during a lull in the rain", b"at low tide", b"when the fog lifted",
    b"just before noon", b"on the morning round", b"after the storm",
)


def cases(seed):
    rng = Random(seed)

    def below(n):
        return int(rng.random() * n)

    def pick(items):
        return items[below(len(items))]

    def sentence():
        return b" ".join((pick(_WHO), pick(_WHAT), pick(_WHERE), pick(_WHEN))) + b"."

    def paragraph():
        return [sentence() for _ in range(3 + below(6))]

    rows = [paragraph() for _ in range(136)]
    documents = []

    def record():
        documents.append(b"\n".join(b" ".join(row) for row in rows))

    record()
    for _ in range(8):
        row = pick(rows)
        row[below(len(row))] = sentence()
        record()

        row = pick(rows)
        at = below(len(row) + 1)
        row[at:at] = [sentence() for _ in range(1 + below(3))]
        record()

        row = pick([r for r in rows if len(r) > 1])
        count = min(len(row) - 1, 1 + below(2))
        at = below(len(row) - count + 1)
        del row[at:at + count]
        record()

        at = below(len(rows) - 1)
        rows[at:at + 2] = [rows[at] + rows[at + 1]]
        record()

        at = max(range(len(rows)), key=lambda i: len(b" ".join(rows[i])))
        row = rows[at]
        mid = len(row) // 2
        rows[at:at + 1] = [row[:mid], row[mid:]]
        record()

        half = len(rows) // 2
        rows[below(half)] = paragraph()
        rows[half + below(half)] = paragraph()
        record()

        count = 16 + below(24)
        at = below(len(rows) - count + 1)
        rows[at:at + count] = [paragraph() for _ in range(count)]
        record()

    return {"harbor-prose": (scan, merge, documents)}
