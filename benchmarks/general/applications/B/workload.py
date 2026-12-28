"""Count workflow states and locate the first escalation in a support export."""

from operator import add
from random import Random


_TAGS = (b"\nN\t", b"\nA\t", b"\nW\t", b"\nP\t", b"\nE\t", b"\nC\t")
_ESCALATED = 4
_WIDTH = 2048


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def choose(items):
        return items[pick(len(items))]

    teams = (b"desk", b"dispatch", b"returns", b"products")
    channels = (b"mail", b"chat", b"portal", b"phone")
    topics = (b"delivery-window", b"assembly", b"missing-piece",
              b"return-label", b"size-guide", b"replacement-part")
    transitions = {b"N": b"AAAAE", b"A": b"WWPWCCE", b"W": b"AAAC",
                   b"P": b"AAEC", b"E": b"AAC", b"C": b"A"}
    header = b"state\tcase\tteam\tchannel\ttopic\n"
    rows = []

    def add_case(status):
        key = b"%06d" % (len(rows) + 1)
        rows.append((status, key, choose(teams), choose(channels), choose(topics)))

    def snapshot():
        return header + b"".join(b"\t".join(row) + b"\n" for row in rows)

    for i in range(1200):
        mix = b"CCCCCWWWWAAAAPPE" if i < 900 else b"NNNNNAAAWWPC"
        add_case(bytes([choose(mix)]))

    # The dashboard opens empty, receives a full board, then polls for updates.
    snapshots = [b"", snapshot()]
    for _ in range(23):
        for _ in range(pick(5)):
            action = pick(12)
            if action < 2:
                add_case(b"N")
                continue
            index = pick(len(rows))
            if rows[index][0] == b"C":
                index = pick(len(rows))
            status, key, team, channel, topic = rows[index]
            if action == 2:
                team = choose(teams)
            else:
                status = bytes([choose(transitions[status])])
            rows[index] = status, key, team, channel, topic
        snapshots.append(snapshot())
    return {"Support case totals and first escalation": tuple(snapshots)}


def _counts(data):
    return tuple(data.count(tag) for tag in _TAGS)


def _report(data, counts):
    first = data.find(_TAGS[_ESCALATED]) + 1 if counts[_ESCALATED] else -1
    return len(data), data[:2], data[-2:], counts, first


def scan(data):
    """Recognize status fields preceded by LF and followed by TAB."""
    return _report(data, _counts(data))


def merge(a, b):
    n, head, tail, counts, first = a
    m, front, back, more, other = b
    if not n:
        return b
    if not m:
        return a
    if 10 in tail and 9 in front:
        # Any tag here spans the join, with LF on the left and TAB on the right.
        seam = tail + front
        totals = tuple(x + y + seam.count(tag) for x, y, tag in zip(counts, more, _TAGS))
        if first < 0:
            offset = seam.find(_TAGS[_ESCALATED])
            if offset >= 0:
                first = n - len(tail) + offset + 1
    else:
        totals = tuple(map(add, counts, more))
    if first < 0 and other >= 0:
        first = n + other
    return n + m, (head + front)[:2], (tail + back)[-2:], totals, first


class _Dashboard:
    def __init__(self):
        self.parts = []
        self.totals = [0] * len(_TAGS)

    def apply(self, data):
        # A part owns up to _WIDTH tag starts and includes two trailing bytes.
        size = len(data)
        offsets = range(0, size - 2, _WIDTH)
        parts, totals = self.parts, self.totals
        while len(parts) > len(offsets):
            _, removed = parts.pop()
            for j, amount in enumerate(removed):
                totals[j] -= amount

        for index, pos in enumerate(offsets):
            if index < len(parts):
                old, prior = parts[index]
                same_size = len(old) == _WIDTH + 2 or pos + len(old) == size
                if same_size and data.startswith(old, pos):
                    continue
            else:
                prior = (0,) * len(_TAGS)
                parts.append(None)
            block = data[pos:pos + _WIDTH + 2]
            counts = _counts(block)
            parts[index] = block, counts
            for j, amount in enumerate(counts):
                totals[j] += amount - prior[j]
        return _report(data, tuple(totals))


def special():
    return _Dashboard()
