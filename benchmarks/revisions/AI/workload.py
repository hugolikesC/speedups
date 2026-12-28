"""Signed sample totals and first moments of edited binary rasters."""

from random import Random


_WIDTH = 256
_M = (1 << 24) - 1
_BIAS = bytes(range(128, 256)) + bytes(range(128))


def _scan(data):
    total = moment = 0
    for position, sample in enumerate(memoryview(data).cast("b"), 1):
        total += sample
        moment += position * sample
    return len(data), total, moment


def _merge(left, right):
    n, s, w = left
    m, t, v = right
    return n + m, s + t, w + v + n * t


def _row_totals(row):
    """Compute both local totals for at most 256 signed samples."""
    n = len(row)
    digits = bytearray(3 * n)
    digits[::3] = row.translate(_BIAS)
    # (1 + M)**i = 1 + i*M modulo M**2. Both coefficients fit below M.
    packed = int.from_bytes(digits, "little")
    zero_based, biased_sum = divmod(packed % (_M * _M), _M)
    return biased_sum - 128 * n, zero_based + biased_sum - 64 * n * (n + 1)


class _Rows:
    __slots__ = ("_previous",)

    def __init__(self):
        self._previous = {}

    def apply(self, data):
        previous = self._previous
        current = {}
        total = moment = 0
        for start in range(0, len(data), _WIDTH):
            row = data[start:start + _WIDTH]
            pair = current.get(row)
            if pair is None:
                pair = previous.get(row)
                if pair is None:
                    pair = _row_totals(row)
                current[row] = pair
            s, w = pair
            total += s
            moment += w + start * s
        self._previous = current
        return len(data), total, moment


def special(scan, merge):
    """Use the signed-moment algebra directly, without calling either callback."""
    return _Rows()


def cases(seed):
    rng = Random(seed)

    def pick(limit):
        return int(rng.random() * limit)

    def samples(count):
        return bytes(pick(256) for _ in range(count))

    rows = []
    documents = []

    def save():
        documents.append(b"".join(rows))

    def stroke(width, height):
        top = pick(len(rows) - height + 1)
        x = pick(_WIDTH - width + 1)
        for y in range(top, top + height):
            row = rows[y]
            # A nonzero XOR changes every sample in the stroke.
            paint = bytes(b ^ (1 + pick(255)) for b in row[x:x + width])
            rows[y] = row[:x] + paint + row[x + width:]

    for cycle in range(8):
        # Start a new raster twice. Otherwise redraw a substantial band.
        count = 64 if cycle in (0, 4) else 8 + pick(25)
        top = pick(64 - count + 1)
        rows[top:top + count] = [samples(_WIDTH) for _ in range(count)]
        save()
        stroke(1, 1)
        save()

        added = 1 + pick(4)
        top = pick(64)
        rows[top:top] = [samples(_WIDTH) for _ in range(added)]
        save()
        stroke(2 + pick(23), 2 + pick(7))
        save()

        # Rotate a band of intact rows, then crop back to 64 rows.
        height = 8 + pick(25)
        top = pick(len(rows) - height + 1)
        band = rows[top:top + height]
        cut = 1 + pick(height - 1)
        rows[top:top + height] = band[cut:] + band[:cut]
        save()
        top = pick(64)
        del rows[top:top + added]
        save()

        stroke(2 + pick(31), 1)
        save()
        if cycle % 2 == 0:
            stroke(1, 1)
        save()

    return {"signed-row-totals": (_scan, _merge, documents)}
