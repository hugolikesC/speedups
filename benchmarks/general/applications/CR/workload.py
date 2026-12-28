"""Preflight the descriptive fields of photos selected for export."""

from random import Random


_ZERO = (0, 0, 0, 0, 0)
_EMPTY = (0, None, None, _ZERO, _ZERO)


def _counts(flags, fields):
    # One independent low bit per byte. Mask after shifting to discard all
    # other bits, including any bits brought across a byte boundary.
    selected = int.from_bytes(flags, "little") & int.from_bytes(b"\x01" * len(flags), "little")
    metadata = int.from_bytes(fields, "little")
    title = selected & metadata
    caption = selected & (metadata >> 1)
    keywords = selected & (metadata >> 2)
    total = selected.bit_count()
    return (total, total - title.bit_count(), total - caption.bit_count(),
            total - keywords.bit_count(), (title & caption & keywords).bit_count())


def scan(data):
    if not data:
        return _EMPTY
    # Count complete adjacent pairs starting at each of the two parities.
    even = _counts(data[:-1:2], data[1::2])
    odd = _counts(data[1:-1:2], data[2::2])
    return len(data), data[0], data[-1], even, odd


def _sum(a, b, c):
    return tuple(x + y + z for x, y, z in zip(a, b, c))


def merge(a, b):
    if not a[0]:
        return b
    if not b[0]:
        return a
    bridge = _ZERO
    if a[2] & 1:
        bits = b[1] & 7
        bridge = (1, 1 - (bits & 1), 1 - ((bits >> 1) & 1),
                  1 - (bits >> 2), int(bits == 7))
    # The right side starts at parity len(left) mod 2. The pair spanning
    # the cut starts one byte earlier, at the opposite parity.
    if a[0] & 1:
        even = _sum(a[3], b[4], bridge)
        odd = _sum(a[4], b[3], _ZERO)
    else:
        even = _sum(a[3], b[3], _ZERO)
        odd = _sum(a[4], b[4], bridge)
    return a[0] + b[0], a[1], b[2], even, odd


def _update(old, answer, data):
    if data == old:
        return answer
    m, n = len(old), len(data)
    if n > m and data.startswith(old):
        return merge(answer, scan(data[m:]))
    shared = min(m, n)
    if shared < 1024 or (m - n) % 2:
        return scan(data)

    # Find disjoint, verified equal ends in blocks down to 128 bytes.
    view = memoryview(old)
    left = right = 0
    step = 1 << (shared.bit_length() - 1)
    while step >= 128:
        if left + right + step <= shared and data.startswith(view[left:left + step], left):
            left += step
        if left + right + step <= shared:
            tail = view[m - right - step:m - right]
            if data.startswith(tail, n - right - step):
                right += step
        step >>= 1

    # Include both crossing pairs. An even start preserves the local parity.
    start = max(0, left - 2)
    trim = max(0, right - 1)
    if (m - start - trim) + (n - start - trim) >= n:
        return scan(data)
    before = scan(old[start:m - trim])
    after = scan(data[start:n - trim])
    even = tuple(x - y + z for x, y, z in zip(answer[3], before[3], after[3]))
    odd = tuple(x - y + z for x, y, z in zip(answer[4], before[4], after[4]))
    return n, data[0], data[-1], even, odd


class _Preflight:
    def __init__(self):
        self.previous = b""
        self.answer = _EMPTY

    def apply(self, data):
        self.answer = _update(self.previous, self.answer, data)
        self.previous = data
        return self.answer


def special():
    return _Preflight()


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # A saved library with star ratings, export selections and color labels.
    size = 8500 + pick(2501)
    library = bytearray()
    for _ in range(size):
        stars = pick(6)
        selected = int(stars >= 4 and pick(4) != 0)
        library.append((pick(5) << 4) | (stars << 1) | selected)
        library.append(pick(8) | (pick(4) << 3))
    shots = [bytes(library)]

    # Import batches, then rate groups of nearby photos in the new album.
    for _ in range(3 + pick(3)):
        for _ in range(180 + pick(101)):
            library.extend((pick(5) << 4, 4 if pick(3) == 0 else 0))
        shots.append(bytes(library))
    cursor = 2 * size
    for _ in range(10 + pick(3)):
        end = cursor + 2 * (12 + pick(20))
        for i in range(cursor, end, 2):
            stars = 1 + pick(5)
            library[i] |= (stars << 1) | int(stars >= 4)
        cursor = end
        shots.append(bytes(library))

    # Tag selected photos by color across albums.
    for field in (4, 1):
        for color in range(1, 5):
            for i in range(0, len(library), 2):
                if library[i] & 1 and library[i] >> 4 == color:
                    library[i + 1] |= field
            shots.append(bytes(library))

    # Remove unreviewed bursts, then finish captions in an older album.
    for _ in range(4):
        count = 5 + pick(14)
        start = cursor + 2 * pick((len(library) - cursor) // 2 - count + 1)
        del library[start:start + 2 * count]
        shots.append(bytes(library))
    cursor = 2 * pick(size - 512)
    for _ in range(9 + pick(5)):
        end = cursor + 2 * (10 + pick(21))
        for i in range(cursor, end, 2):
            library[i + 1] |= 2
        cursor = end
        shots.append(bytes(library))
    return {"Photo export metadata preflight": tuple(shots)}
