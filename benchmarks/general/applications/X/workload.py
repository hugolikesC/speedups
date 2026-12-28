"""Summarize active ticket states in complete support queue exports."""

from random import Random


_STATUS = (b"[NEW]", b"[ACT]", b"[HLD]", b"[ESC]", b"[END]")
_CHANNELS = (b"chat", b"email", b"phone", b"portal")
_TOPICS = (b"delivery", b"returns", b"setup", b"warranty", b"billing")
_PAGE = 2048


def _counts(data):
    return (data.count(b"[NEW]"), data.count(b"[ACT]"),
            data.count(b"[HLD]"), data.count(b"[ESC]"))


def scan(data):
    return _counts(data) + (data[:4], data[-4:])


def merge(a, b):
    # All markers are five bytes. Neither four-byte edge can hold one.
    x, y, z, w = _counts(a[5] + b[4])
    return (a[0] + b[0] + x, a[1] + b[1] + y,
            a[2] + b[2] + z, a[3] + b[3] + w,
            (a[4] + b[4])[:4], (a[5] + b[5])[-4:])


class _Queue:
    __slots__ = ("pages",)

    def __init__(self):
        self.pages = ()

    def apply(self, data):
        n = len(data)
        if n <= _PAGE + 4:
            self.pages = ()
            return scan(data)

        # Each page owns the starts in its first 2048 bytes and borrows
        # four more bytes to finish any marker starting there.
        old = self.pages
        fresh = []
        new = active = held = escalated = 0
        for i, start in enumerate(range(0, n - 4, _PAGE)):
            stop = min(n, start + _PAGE + 4)
            if (i < len(old) and len(old[i][0]) == stop - start
                    and data.startswith(old[i][0], start)):
                page = old[i]
            else:
                part = data[start:stop]
                page = (part, _counts(part))
            fresh.append(page)
            a, b, c, d = page[1]
            new += a
            active += b
            held += c
            escalated += d
        self.pages = fresh
        return new, active, held, escalated, data[:4], data[-4:]


def special():
    return _Queue()


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def ticket(number, status):
        channel = _CHANNELS[draw(len(_CHANNELS))]
        topic = _TOPICS[draw(len(_TOPICS))]
        return (f"T{number:06d} ".encode("ascii"), status, b" " + channel + b" " + topic + b"\n")

    def snapshot():
        return b"".join(code + _STATUS[state] + tail for code, state, tail in rows)

    number = 10000 + draw(50000)
    rows = [ticket(number + i, draw(5)) for i in range(820)]
    number += len(rows)
    exports = [snapshot()]
    transitions = ((1, 1, 3), (2, 3, 4), (1, 4), (1, 4), (0,))
    for poll in range(1, 31):
        if poll % 12 == 0:
            # Reconcile a feed of imported tickets and archive closed work.
            rows = [row for row in rows if row[1] != 4]
            for _ in range(100 + draw(40)):
                rows.append(ticket(number, draw(4)))
                number += 1
            rows.sort(key=lambda row: (row[1], row[0]))
        else:
            for _ in range(1 + draw(3)):
                i = draw(len(rows))
                code, state, tail = rows[i]
                choices = transitions[state]
                rows[i] = (code, choices[draw(len(choices))], tail)
            if draw(5) == 0:
                rows.append(ticket(number, 0))
                number += 1
        exports.append(snapshot())
    return {"Customer support queue status counts": tuple(exports)}
