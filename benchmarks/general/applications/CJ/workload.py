"""Audit the priority order of an equipment rental queue after each export."""

from random import Random


_STANDARD = b"|S\n"
_PRIORITY = b"|P\n"
_WIDTH = 20


def scan(data):
    """Count standard tickets before priority tickets and retain both edges."""
    groups = data.split(_PRIORITY)
    tail = groups.pop()
    standard = inversions = 0
    for group in groups:
        standard += group.count(_STANDARD)
        inversions += standard
    standard += tail.count(_STANDARD)
    return standard, len(groups), inversions, data[:2], data[-2:]


def merge(a, b):
    sa, pa, ia, head_a, tail_a = a
    sb, pb, ib, head_b, tail_b = b
    # A three-byte marker can cross the join only once. Put it after a.
    bridge = tail_a + head_b
    if _STANDARD in bridge:
        sa += 1
    elif _PRIORITY in bridge:
        pa += 1
        ia += sa
    return (sa + sb, pa + pb, ia + ib + sa * pb,
            (head_a + head_b)[:2], (tail_a + tail_b)[-2:])


def _statuses(data):
    # Prove the stride is safe even when given arbitrary binary input.
    n, partial = divmod(len(data), _WIDTH)
    if (not partial and data[_WIDTH-1::_WIDTH] == b"\n" * n
            and data[_WIDTH-3::_WIDTH] == b"|" * n and data.count(b"\n") == n):
        return data[_WIDTH-2::_WIDTH]
    lines = data.split(b"\n")
    lines.pop()  # A line without its final newline contributes no marker.
    return bytes(line[-1] for line in lines if len(line) >= 2 and line[-2] == 124)


class _QueueAudit:
    __slots__ = ("previous", "counts")

    def __init__(self):
        self.previous = None
        self.counts = None

    def apply(self, data):
        flags = _statuses(data)
        if flags != self.previous:
            first = flags.find(b"S")
            last = flags.rfind(b"P")
            standard = inversions = 0
            if 0 <= first < last:
                # Every group is followed by a P, including the last excluded P.
                for part in flags[first:last].split(b"P"):
                    standard += part.count(b"S")
                    inversions += standard
            self.counts = flags.count(b"S"), flags.count(b"P"), inversions
            self.previous = flags
        return self.counts + (data[:2], data[-2:])


def special():
    return _QueueAudit()


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    n = 640 + pick(225)
    first_id = 100000 + pick(700000)
    rows = []
    for i in range(n):
        depot, days, units = 1 + pick(24), 1 + pick(14), 1 + pick(8)
        flag = "PPSSSSSSSH"[pick(10)]
        text = f"R{first_id + i:06d}|{depot:03d}|{days:02d}|{units:02d}|{flag}\n"
        rows.append(text.encode("ascii"))

    # Opening dispatch order gives priority tickets precedence within the pool.
    rows.sort(key=lambda row: row[-2:] != b"P\n")
    exports = [b"".join(rows)]
    for _ in range(31):
        # Upgrades, releases from hold and cancellations of priority service.
        for _ in range(1 + pick(4)):
            i = pick(n)
            old = rows[i][-2:]
            if old == b"S\n":
                flag = b"P\n" if pick(4) else b"H\n"
            elif old == b"H\n":
                flag = b"S\n" if pick(4) else b"P\n"
            else:
                flag = b"S\n"
            rows[i] = rows[i][:-2] + flag
        # Staff reorder nearby pickups as equipment becomes available.
        for _ in range(3 + pick(6)):
            i = pick(n)
            dest = min(n - 1, max(0, i + pick(51) - 25))
            rows.insert(dest, rows.pop(i))
        exports.append(b"".join(rows))
    return {"Equipment rental priority queue audit": tuple(exports)}
