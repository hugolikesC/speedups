"""Mass and volume of complete parcels on a polled dispatch manifest."""

from random import Random


_NAME = "Outbound depot manifest totals"
_BLOCK = 1024


def _reply(n, columns, tail):
    # Keep every byte in the column sums. Only complete records contribute
    # to the reported load.
    grams = columns[0] + 256 * columns[1]
    decilitres = columns[2] + 256 * columns[3]
    pending = n % 4
    if pending:
        fragment = tail[-pending:]
        grams -= int.from_bytes(fragment[:2], "little")
        if pending == 3:
            decilitres -= fragment[2]
    return (n // 4, grams, decilitres), n, columns, tail


def scan(data):
    columns = (sum(data[::4]), sum(data[1::4]),
               sum(data[2::4]), sum(data[3::4]))
    return _reply(len(data), columns, data[-3:])


def merge(a, b):
    _, n, left, prefix_tail = a
    _, m, right, suffix_tail = b
    # The first byte of b occupies column n modulo four in a + b.
    offset = n % 4
    if offset:
        right = right[-offset:] + right[:-offset]
    columns = tuple(x + y for x, y in zip(left, right))
    return _reply(n + m, columns, (prefix_tail + suffix_tail)[-3:])


def _refresh(old, reply, data):
    n, m = len(data), len(old)
    if n == m:
        # Exclude equal blocks on either side of a possible remeasurement.
        lo, hi = 0, n
        while lo + _BLOCK <= hi and data.startswith(old[lo:lo + _BLOCK], lo):
            lo += _BLOCK
        while hi - _BLOCK >= lo and data.endswith(old[hi - _BLOCK:hi], lo, hi):
            hi -= _BLOCK
    elif n > m and data.startswith(old):
        lo, hi = m, n
    elif m > n and old.startswith(data):
        lo, hi = n, m
    else:
        return scan(data)

    # Start both slices at a record boundary, including any shared partial row.
    lo -= lo % 4
    if 2 * (hi - lo) >= n:
        return scan(data)
    prior = reply[2]
    columns = tuple(prior[i] + sum(data[lo+i:hi:4]) - sum(old[lo+i:hi:4])
                    for i in range(4))
    return _reply(n, columns, data[-3:])


class _Manifest:
    def __init__(self):
        self.data = b""
        self.reply = scan(b"")

    def apply(self, data):
        if data != self.data:
            self.reply = _refresh(self.data, self.reply, data)
            self.data = data
        return self.reply


def special():
    return _Manifest()


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def parcel():
        volume = 3 + pick(97) if pick(5) else 100 + pick(860)
        grams = 25 + volume * (8 + pick(31))
        return grams.to_bytes(2, "little") + volume.to_bytes(2, "little")

    manifest = bytearray()
    for _ in range(1600 + pick(801)):
        manifest.extend(parcel())
    polls = [bytes(manifest)]
    interrupted = pick(8)
    for cart in range(8):
        for _ in range(2 + pick(3)):
            polls.append(bytes(manifest))
        batch = b"".join(parcel() for _ in range(8 + pick(41)))
        if cart == interrupted:
            missing = 1 + pick(3)
            manifest.extend(batch[:-missing])
            polls.append(bytes(manifest))
            manifest.extend(batch[-missing:])
        else:
            manifest.extend(batch)
        polls.append(bytes(manifest))

        if cart % 4 == 3:
            # A quality check revises an earlier parcel between cart imports.
            for _ in range(2):
                polls.append(bytes(manifest))
            start = 4 * pick(len(manifest) // 4)
            manifest[start:start + 4] = parcel()
            polls.append(bytes(manifest))

    return {_NAME: tuple(polls)}
