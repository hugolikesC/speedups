"""Scattered corrections to a vibration trace from an eight-bit sensor."""
from random import Random


_LIMIT = 12
_OUT = bytes(int(b < 32 or b >= 224) for b in range(256))
_HIT = b"\x00" + b"\x01" * _LIMIT
_QUIET = bytes(96 + (b & 63) for b in range(256))
_PEAK = bytes((b & 31) + (224 if b >= 128 else 0) for b in range(256))


def _tables():
    transitions, costs = [], []
    zero = (0,) * 256
    for s in range(_LIMIT + 1):
        advance = min(s + 1, _LIMIT)
        transitions.append(tuple(advance if flag else 0 for flag in _OUT))
        costs.append(tuple(_OUT) if s == _LIMIT - 1 else zero)
    return tuple(transitions), tuple(costs)


def _suffix(flags):
    last = flags.rfind(b"\x00", -_LIMIT)
    return _LIMIT if last < 0 else len(flags) - 1 - last


class _Monitor:
    def __init__(self, initial):
        # One in-band flag before sample zero also counts a run at the start.
        self.flags = flags = bytearray(b"\x00")
        flags.extend(initial.translate(_OUT))
        self.result = _suffix(flags), flags.count(_HIT)

    def value(self):
        return self.result

    def replace(self, start, stop, data):
        flags = self.flags
        patch = data.translate(_OUT)
        a, b = start + 1, stop + 1
        end = a + len(patch)
        if end == b and flags.startswith(patch, a):
            return self.result

        # Only matches starting in [a - 12, b) can disappear. A match
        # starting exactly at b moves intact with the surviving suffix.
        left = max(0, a - _LIMIT)
        state, alarms = self.result
        if left == 0 and b + _LIMIT >= len(flags):
            alarms = 0  # The old interval covers every possible start.
        elif alarms:
            alarms -= flags.count(_HIT, left, b + _LIMIT)
        flags[a:b] = patch
        alarms += flags.count(_HIT, left, end + _LIMIT)
        if len(flags) - end < _LIMIT:
            state = _suffix(flags)
        self.result = state, alarms
        return self.result


def special(initial, transitions, costs):
    """Use the fixed sensor rules on any byte sequence."""
    return _Monitor(initial)


def _burst(rng, n):
    return rng.randbytes(n).translate(_PEAK)


def _repair(rng, kind):
    """Left context, received bytes, corrected bytes and right context."""
    if kind < 4:
        # A boundary reading, missing sample or duplicate near the threshold.
        pulse = _burst(rng, _LIMIT - 1)
        k = rng.randrange(1, len(pulse))
        old, new = ((b"\x20", b"\x1f"), (b"\xe0", b"\xdf"),
                    (b"", b"\xe0"), (pulse[k - 1:k], b""))[kind]
        return pulse[:k], old, new, pulse[k:]
    if kind < 6:
        # Recover or remove a quiet interval between two sustained bursts.
        gap = rng.randbytes(rng.randrange(1, 6)).translate(_QUIET)
        old, new = (b"", gap) if kind == 4 else (gap, b"")
        return (_burst(rng, rng.randrange(_LIMIT, 21)), old, new,
                _burst(rng, rng.randrange(_LIMIT, 21)))
    if kind < 8:
        # A reversed sensor lead changed polarity but preserved the bands.
        raw = rng.randbytes(rng.randrange(8, 65))
        old = raw.translate(_QUIET if kind == 6 else _PEAK)
        return b"", old, bytes(255 - b for b in old), b""

    # A recovered packet fragment can add or remove two complete alarms.
    pair = (_burst(rng, rng.randrange(_LIMIT, 19)) + b"\x80"
            + _burst(rng, rng.randrange(_LIMIT, 19)))
    quiet = rng.randbytes(rng.choice((16, 32, 48))).translate(_QUIET)
    old, new = (quiet, pair) if kind == 8 else (pair, quiet)
    return b"", old, new, b""


def cases(seed: int) -> dict[str, tuple]:
    rng = Random(seed)
    packets = [_burst(rng, _LIMIT - 1) + b"\x80"]
    jobs = []
    kinds = list(range(10)) + [rng.randrange(10) for _ in range(70)]
    rng.shuffle(kinds)
    for kind in kinds:
        packet = bytearray(rng.randbytes(640).translate(_QUIET))
        # Put an independent intact burst in the other half of the packet.
        site, other = rng.randrange(24, 232), rng.randrange(344, 552)
        if rng.randrange(2):
            site, other = other, site
        intact = _burst(rng, rng.randrange(2, 26))
        packet[other:other + len(intact)] = intact
        left, old, new, right = _repair(rng, kind)
        received = left + old + right
        packet[site:site + len(received)] = received
        jobs.append((len(packets), site + len(left), len(old), new))
        packets.append(bytes(packet))

    last = len(packets)
    packets.append(b"\x80" + _burst(rng, _LIMIT - 1))
    rng.shuffle(jobs)
    # Corrections to the two partial end packets arrive between other repairs.
    tail = len(packets[last])
    ends = [(0, 0, 0, b"\x1f"), (last, tail, 0, b"\xe0"),
            (0, 0, 1, b"\x20"), (last, tail, 1, b""),
            (last, tail, 0, b"\xdf"), (last, tail + 1, 0, _burst(rng, 4)),
            (last, tail, 1, b"\xe0")]
    for i, job in enumerate(ends):
        jobs.insert(i * 13, job)

    lengths = list(map(len, packets))
    edits = []
    for index, offset, removed, data in jobs:
        start = sum(lengths[:index]) + offset
        edits.append((start, start + removed, data))
        lengths[index] += len(data) - removed
    transitions, costs = _tables()
    return {"sustained-alarm": (b"".join(packets), transitions, costs, edits)}
