"""Volleyball attack outcomes from a live play-by-play feed."""

from random import Random


_TAGS = (b"[HK]", b"[HE]", b"[HC]", b"[AK]", b"[AE]", b"[AC]")


def scan(data):
    """Return six counts and the two short boundaries needed for merging."""
    return tuple(data.count(tag) for tag in _TAGS), data[:3], data[-3:]


def merge(a, b):
    left, first, tail = a
    right, head, last = b
    seam = tail + head
    counts = tuple(x + y + seam.count(tag)
                   for x, y, tag in zip(left, right, _TAGS))
    return counts, (first + head)[:3], (tail + last)[-3:]


class _LiveTotals:
    __slots__ = ("previous", "answer")

    def __init__(self):
        self.previous = b""
        self.answer = scan(b"")

    def apply(self, data):
        previous = self.previous
        if data == previous:
            return self.answer
        n = len(previous)
        if n and len(data) > n and data.startswith(previous):
            # No four-byte tag fits entirely in the old three-byte tail.
            start = max(0, n - 3)
            counts = tuple(old + data.count(tag, start)
                           for old, tag in zip(self.answer[0], _TAGS))
            self.answer = counts, data[:3], data[-3:]
        else:
            self.answer = scan(data)
        self.previous = data
        return self.answer


def special():
    return _LiveTotals()


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def rally(number):
        home = pick(2)
        lines = []
        for attempt in range(1, 6):
            side = "H" if home else "A"
            if attempt < 5 and draw() < 0.42:
                outcome = "C"
            else:
                outcome = "K" if draw() < 0.78 else "E"
            zone = 1 + pick(6)
            line = f"rally={number:03d} attack={attempt} zone={zone} [{side}{outcome}]\n"
            lines.append(line.encode("ascii"))
            if outcome != "C":
                break
            home = 1 - home
        return b"".join(lines)

    feed = bytearray()
    played = 100 + pick(21)
    for number in range(1, played + 1):
        feed.extend(rally(number))
    polls = [bytes(feed) for _ in range(4)]
    for turn in range(1, 9):
        addition = rally(played + turn)
        if turn == 3:
            # One poll arrives before the final closing bracket and newline.
            feed.extend(addition[:-2])
            polls.append(bytes(feed))
            feed.extend(addition[-2:])
        else:
            feed.extend(addition)
        polls.extend(bytes(feed) for _ in range(3 + pick(4)))
        if turn == 6:
            # A scorer corrects the most recent terminal attack.
            feed[-3] = ord("K") if feed[-3] == ord("E") else ord("E")
            polls.append(bytes(feed))
    return {"Live volleyball attack statistics": tuple(polls)}
