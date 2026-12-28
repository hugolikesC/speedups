"""Count live, refillable and sold-out products in a shop inventory image."""

from random import Random


# Encode an ordinary positive quantity as 0, zero as 1 and byte 255 as 2.
# Each marker uses a different bit. Only a shelf byte of 255 means inactive.
_CATEGORY = b"\x01" + b"\x00" * 254 + b"\x02"
_EMPTY = (0, None, None, (0, 0, 0), (0, 0, 0))


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    size = 6144 + pick(2049)
    slots = list(range(size))
    for i in range(size - 1, 0, -1):
        j = pick(i + 1)
        slots[i], slots[j] = slots[j], slots[i]

    split = size * 4 // 5
    frequent = slots[:8]
    regular = slots[8:split]
    inactive = slots[split:]
    stock = bytearray((255, 0)) * size
    for i in frequent:
        stock[2 * i] = 12 + pick(9)
        stock[2 * i + 1] = 110 + pick(71)
    for i in regular:
        stock[2 * i] = pick(16)
        stock[2 * i + 1] = 0 if pick(3) == 0 else 1 + pick(36)

    images = [bytes(stock)]
    for poll in range(1, 32 + pick(13)):
        # Periodic assortment edits preserve the slot of each product.
        if poll % 5 == 0:
            add = pick(2)
            source, dest = (inactive, regular) if add else (regular, inactive)
            for _ in range(1 + pick(5)):
                i = source.pop(pick(len(source)))
                dest.append(i)
                if add:
                    stock[2 * i] = 1 + pick(12)
                    stock[2 * i + 1] = pick(25)
                else:
                    stock[2 * i + 1] += stock[2 * i]
                    stock[2 * i] = 255

        # Most visits are to promoted products. An empty facing triggers
        # a refill from the back room, otherwise the visit removes stock.
        for _ in range(10 + pick(16)):
            group = frequent if pick(4) else regular
            k = 2 * group[pick(len(group))]
            if stock[k]:
                stock[k] -= 1
            else:
                transfer = min(12, stock[k + 1])
                stock[k] = transfer
                stock[k + 1] -= transfer
        images.append(bytes(stock))
    return {"Store shelf availability and refill counts": tuple(images)}


def _low_bits(n):
    return int.from_bytes(b"\x01" * ((n + 1) // 2), "little")


def _tally(pairs, marks, zeros, both, tail):
    # The last possible shelf byte may lack its stockroom partner.
    empty = zeros.bit_count()
    inactive = marks.bit_count() - empty
    return (pairs - inactive + (tail == 2), empty - both - (tail == 1), both)


def _summary(codes, low):
    n = len(codes)
    if not n:
        return _EMPTY
    even = int.from_bytes(codes[::2], "little")
    odd = int.from_bytes(codes[1::2], "little")
    ez, oz = even & low, odd & low
    # A pair starting at an odd position ends in the next even byte.
    both_even = (ez & oz).bit_count()
    both_odd = (oz & (ez >> 8)).bit_count()
    end = codes[-1]
    a = _tally(n // 2, even, ez, both_even, end if n % 2 else None)
    b = _tally((n - 1) // 2, odd, oz, both_odd, None if n % 2 else end)
    return n, codes[0], end, a, b


def scan(data):
    return _summary(data.translate(_CATEGORY), _low_bits(len(data)))


def _add(x, y):
    return x[0] + y[0], x[1] + y[1], x[2] + y[2]


def merge(a, b):
    n, first, last, even, odd = a
    m, head, end, right_even, right_odd = b
    if not n:
        return b
    if not m:
        return a
    seam = (int(last != 2), int(last == 1 and head != 1), int(last == 1 and head == 1))
    if n % 2:
        right_even, right_odd = right_odd, right_even
        even = _add(even, seam)
    else:
        odd = _add(odd, seam)
    return n + m, first, end, _add(even, right_even), _add(odd, right_odd)


class _Desk:
    def __init__(self):
        self.codes = b""
        self.low = 0
        self.answer = _EMPTY

    def apply(self, data):
        codes = data.translate(_CATEGORY)
        if codes != self.codes:
            if len(codes) != len(self.codes):
                self.low = _low_bits(len(codes))
            self.answer = _summary(codes, self.low)
            self.codes = codes
        return self.answer


def special():
    return _Desk()
