"""Customer turns in successive snapshots of a support review panel."""

from random import Random


_CLOSE = b"\x00"
_CUSTOMER = b"\x01"
_AGENT = b"\x02"
_NOTE = b"\x03"
_IGNORE = bytes(range(3, 256))


def _summary(tags):
    replies = tags.count(_AGENT)
    closes = tags.count(_CLOSE)
    runs = tags.replace(_AGENT, _CLOSE).split(_CLOSE)
    return (len(tags) - replies - closes, replies, closes,
            tags.count(b"\x01\x02"), tags.count(b"\x01\x00"),
            max(map(len, runs)), len(runs[0]), len(runs[-1]),
            tags[0] if tags else None)


def scan(data):
    return _summary(data.translate(None, _IGNORE))


def merge(a, b):
    ac, ar, ae, answered_a, missed_a, peak_a, lead_a, tail_a, first_a = a
    bc, br, be, answered_b, missed_b, peak_b, lead_b, tail_b, first_b = b
    if first_a is None:
        return b
    if first_b is None:
        return a
    # Only the last turn on the left can cross the join.
    return (ac + bc, ar + br, ae + be,
            answered_a + answered_b + (tail_a > 0 and first_b == 2),
            missed_a + missed_b + (tail_a > 0 and first_b == 0),
            max(peak_a, peak_b, tail_a + lead_b),
            lead_a + lead_b if ar == ae == 0 else lead_a,
            tail_a + tail_b if br == be == 0 else tail_b,
            first_a)


class _Panel:
    __slots__ = ("raw", "tags", "answer")

    def __init__(self):
        self.raw = b""
        self.tags = bytearray()
        self.answer = _summary(b"")

    def apply(self, data):
        if data.startswith(self.raw):
            if len(data) == len(self.raw):
                return self.answer
            extra = data[len(self.raw):].translate(None, _IGNORE)
            if extra:
                self.answer = merge(self.answer, _summary(extra))
                self.tags.extend(extra)
        else:
            tags = data.translate(None, _IGNORE)
            if tags != self.tags:
                self.answer = _summary(tags)
                self.tags = bytearray(tags)
        self.raw = data
        return self.answer


def special():
    return _Panel()


_TOPICS = (
    (b"Can I get a spare lid for this jar?", b"Assigned to spare parts",
     b"The lid is available separately."),
    (b"Does the lamp come in dark green?", b"Assigned to product advice",
     b"The green version is due next week."),
    (b"Can the order ship in two boxes?", b"Assigned to packing",
     b"Separate cartons are available."),
    (b"Can I exchange the mug for a larger one?", b"Assigned to exchanges",
     b"The larger size is available for exchange."),
)
_FOLLOWUPS = (b"Any update on this?", b"Is there another option?",
              b"Could you check again?", b"Is that available today?")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def session(busy):
        question, route, reply = _TOPICS[pick(len(_TOPICS))]
        opening = _CUSTOMER + question + _NOTE + route
        for _ in range(pick(4 if busy else 2)):
            opening += _CUSTOMER + _FOLLOWUPS[pick(len(_FOLLOWUPS))]
        full = opening
        if pick(4 if busy else 10):
            full += _AGENT + reply
            if pick(3) == 0:
                full += _CUSTOMER + b"Thanks for checking."
                if pick(2):
                    full += _AGENT + b"Glad to help."
        return opening, full + _CLOSE

    snapshots = []
    archive = [session(False)[1] for _ in range(32)]

    # Routine traffic. Observe the live thread before and after closing it.
    for _ in range(6):
        opening, closed = session(False)
        snapshots.append(b"".join(archive) + opening)
        archive.append(closed)
        snapshots.append(b"".join(archive))

    # Rush. Each refresh imports a batch of closed threads, expiring old ones.
    for _ in range(12):
        archive.extend(session(True)[1] for _ in range(3 + pick(4)))
        archive = archive[-64:]
        snapshots.append(b"".join(archive))

    # Reviewers add notes, correct a speaker tag or restore a missing reply.
    for _ in range(12):
        pos = pick(len(archive))
        record = archive[pos]
        if pick(2):
            record = record[:-1] + _NOTE + b"Review complete" + _CLOSE
        elif _AGENT in record:
            record = record.replace(_AGENT, _NOTE, 1)
        else:
            record = record[:-1] + _AGENT + b"Checking availability." + _CLOSE
        archive[pos] = record
        snapshots.append(b"".join(archive))

    # Switch to a quieter desk where some refreshes have no new sessions.
    archive = [session(False)[1] for _ in range(24)]
    for _ in range(12):
        if pick(3) == 0:
            archive.append(session(False)[1])
        snapshots.append(b"".join(archive))
    return {"Customer support response turns": tuple(snapshots)}
