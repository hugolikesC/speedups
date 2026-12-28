"""Live repairs of an interleaved, 16-sensor load strip."""

from random import Random


def _capture(pick):
    """Generate offset-binary readings for a moving contact and a second pass."""
    bias = [pick(9) - 4 for _ in range(16)]
    origin = pick(240)
    data = bytearray()
    for t in range(origin, origin + 5120):
        sweep = t // 120
        center = 120 - abs(t % 240 - 120)
        height = 0 if sweep % 7 == 0 else 68 + (19 * sweep) % 51
        second = 72 if sweep % 3 == 2 else 0
        for j in range(16):
            load = max(0, height - 5 * abs(8 * j - center))
            load += max(0, second - 4 * abs(8 * j + center - 120))
            data.append(min(255, 128 + bias[j] + pick(7) - 3 + load))
    return bytes(data)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    source = _capture(pick)
    end = 65_536 - 9
    damaged = bytearray(source[:end])
    # Record each fault in clean source coordinates. Work from right to left
    # so earlier sites keep those coordinates while constructing the capture.
    repairs = []
    sizes = (1, 2, 7, 15, 16, 17, 31, 61, 128, 257, 512)
    for i in reversed(range(3 * len(sizes))):
        site = 1920 * i + 64 + pick(768)
        size = sizes[i // 3]
        if i % 3 == 0:
            del damaged[site:site + size]
            repairs.append((site, 0, size))
        elif i % 3 == 1:
            damaged[site:site] = source[site:site + size]
            repairs.append((site, size, 0))
        else:
            damaged[site:site + size] = bytes(size)
            repairs.append((site, size, size))

    # Recover the front fragment and complete the current partial sweep.
    missed = 1 + pick(15)
    initial = bytes(damaged[missed:])
    length = len(damaged)
    edits = [(0, 0, source[:missed]), (length, length, source[end:end + 9])]
    end += 9
    length += 9
    # Incoming data shares the queue with retransmissions for the old capture.
    packets = 34
    while packets or repairs:
        k = pick(packets + len(repairs))
        if k >= len(repairs):
            size = 64 + pick(257)
            edits.append((length, length, source[end:end + size]))
            length += size
            end += size
            packets -= 1
        else:
            site, bad, good = repairs.pop(k)
            # Only unrepaired faults to the left displace this source offset.
            start = site + sum(b - g for p, b, g in repairs if p < site)
            edits.append((start, start + bad, source[site:site + good]))
            length += good - bad

    # Rewind the unconfirmed tail, then accept the final contiguous transfer.
    cut = end - 32 - pick(96)
    edits.extend(((cut, end, b""), (cut, cut, source[cut:])))
    transitions = tuple(((j + 1) % 16,) * 256 for j in range(16))
    costs = tuple(tuple((2 * j - 15) * (b - 128) for b in range(256))
                  for j in range(16))
    return {"load-strip": (initial, transitions, costs, edits)}


# One unsigned byte sum per local lane, packed from low to high. The extra
# width also prevents carries in the two dot products used for the answer.
_WIDTH = 48
_MASK = (1 << _WIDTH) - 1
_RING = (1 << (16 * _WIDTH)) - 1
_HIGH = 15 * _WIDTH
_RIGHT = sum(j << ((15 - j) * _WIDTH) for j in range(16))
_LEFT = sum((15 - j) << ((15 - j) * _WIDTH) for j in range(16))
_BLOCK = 4096


def _pack(data):
    if len(data) <= 16:
        return sum(b << (j * _WIDTH) for j, b in enumerate(data))
    return sum(sum(data[j::16]) << (j * _WIDTH) for j in range(16))


def _shift(word, offset):
    """Rotate lane sums forward by the preceding byte count."""
    bits = (offset & 15) * _WIDTH
    if not bits:
        return word
    return ((word << bits) & _RING) | (word >> (16 * _WIDTH - bits))


def _cut(data, word, at):
    """Split at a byte boundary. Rescan only the shorter side."""
    a, b = data[:at], data[at:]
    if len(a) <= len(b):
        x = _pack(a)
        y = _shift(word - x, -at)
    else:
        y = _pack(b)
        x = word - _shift(y, at)
    return (a, x), (b, y)


# Each stack starts with a zero-length sentinel. The top entry records
# (total length, aggregate in document order, block bytes, block lane sums).
# On the right of the cursor the top is the first block in document order.
_EMPTY = (0, 0, b"", 0)


def _push(stack, data, word, right):
    if len(stack) > 1 and len(stack[-1][2]) + len(data) <= _BLOCK:
        _, _, other, sums = stack.pop()
        if right:
            word += _shift(sums, len(data))
            data += other
        else:
            word = sums + _shift(word, len(other))
            data = other + data
    n, total, _, _ = stack[-1]
    if right:
        total = word + _shift(total, len(data))
    else:
        total += _shift(word, n)
    stack.append((n + len(data), total, data, word))


def _grow(dst, src, needed, right):
    """Move surviving bytes from the opposite stack to this one."""
    while needed:
        _, _, data, word = src.pop()
        if len(data) > needed:
            a, b = _cut(data, word, len(data) - needed if right else needed)
            take, leave = (b, a) if right else (a, b)
            _push(src, *leave, not right)
            data, word = take
        _push(dst, data, word, right)
        needed -= len(data)


def _trim(stack, keep, right):
    """Discard blocks up to the desired length, retaining any partial block."""
    while stack[-1][0] > keep:
        _, _, data, word = stack.pop()
        rest = keep - stack[-1][0]
        if rest > 0:
            a, b = _cut(data, word, len(data) - rest if right else rest)
            _push(stack, *(b if right else a), right)
            return


class _Strip:
    def __init__(self, initial):
        self._left = [_EMPTY]
        self._right = [_EMPTY]
        self._answer = (0, 0)
        self.replace(0, 0, initial)

    def value(self):
        return self._answer

    def replace(self, start, stop, data):
        if start == stop and not data:
            return self._answer
        left, right = self._left, self._right
        n, m = left[-1][0], right[-1][0]
        suffix = n + m - stop
        if n < start:
            _grow(left, right, start - n, False)
        elif m < suffix:
            _grow(right, left, suffix - m, True)
        _trim(left, start, False)
        _trim(right, suffix, True)
        for offset in range(0, len(data), _BLOCK):
            piece = data[offset:offset + _BLOCK]
            _push(left, piece, _pack(piece), False)

        n, x, _, _ = left[-1]
        m, y, _, _ = right[-1]
        raw = x + _shift(y, n)
        hi = ((raw * _RIGHT) >> _HIGH) & _MASK
        lo = ((raw * _LEFT) >> _HIGH) & _MASK
        r = (n + m) & 15
        # Complete sweeps cancel the 128 baseline. Only the tail needs it.
        self._answer = (r, hi - lo + 128 * r * (16 - r))
        return self._answer


def special(initial, transitions, costs):
    """For the load-strip tables only. Every byte and valid splice is accepted."""
    return _Strip(initial)
