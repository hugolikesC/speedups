"""Count work orders and directional guide changes in a carton line plan."""

from random import Random
import re


_LABEL = "Carton line work orders and guide changes"
_HEADER = rb"\x1e([NW])"


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    serial = 1000000 + pick(8000000)

    def orders(count):
        nonlocal serial
        result = []
        # The planner groups work by carton family within each dispatch lot.
        while len(result) < count:
            wide = pick(5) < 2
            code = "W" if wide else "N"
            base = 5000 if wide else 1000
            for _ in range(min(5 + pick(20), count - len(result))):
                part = base + pick(4000)
                quantity = 1 + pick(96)
                line = f"\x1e{code},{serial},{part},{quantity}\n"
                result.append(line.encode("ascii"))
                serial += 1
        return result

    snapshots = []
    for _ in range(5):
        queue = orders(320 + pick(161))
        snapshots.append(b"".join(queue))
        for _ in range(6):
            done = len(queue) * (40 + pick(26)) // 100
            queue = orders(4 + pick(9)) + queue[done:]
            queue.extend(orders(320 + pick(161) - len(queue)))
            snapshots.append(b"".join(queue))
    return {_LABEL: tuple(snapshots)}


def scan(data):
    codes = b"".join(re.findall(_HEADER, data))
    return (data[:1], data[-1:], codes[:1], codes[-1:],
            codes.count(b"N"), codes.count(b"W"),
            codes.count(b"NW"), codes.count(b"WN"))


def merge(a, b):
    if not a[0]:
        return b
    if not b[0]:
        return a
    # At most one order header can straddle this boundary.
    mid = b[0] if a[1] == b"\x1e" and b[0] in (b"N", b"W") else b""
    bridge = a[3] + mid + b[2]
    return (a[0], b[1], a[2] or mid or b[2], b[3] or mid or a[3],
            a[4] + b[4] + (mid == b"N"), a[5] + b[5] + (mid == b"W"),
            a[6] + b[6] + bridge.count(b"NW"),
            a[7] + b[7] + bridge.count(b"WN"))


class _Plan:
    def __init__(self):
        self.headers = re.compile(_HEADER).findall

    def apply(self, data):
        codes = b"".join(self.headers(data))
        first, last = codes[:1], codes[-1:]
        wide = codes.count(b"W")
        widen = codes.count(b"NW")
        # The two directions alternate. Endpoints determine the imbalance.
        narrow = widen + (first == b"W") - (last == b"W")
        return (data[:1], data[-1:], first, last, len(codes) - wide, wide,
                widen, narrow)


def special():
    return _Plan()
