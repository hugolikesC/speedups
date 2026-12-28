"""Preflight a rotating gallery display from full catalogue snapshots."""

from random import Random


_CARD = 12
_CONTINUATION = 4
_MATERIALS = (b"Glass", b"Bronze", b"Oak", b"Porcelain", b"Stoneware", b"Brass")
_OBJECTS = (b"tile", b"vase", b"plaque", b"panel", b"bowl", b"box")
_DETAILS = (
    b"Look for the narrow band of stars at the rim.",
    b"The side facing the window has a lighter surface.",
    b"The maker repeated the same shape in three sizes.",
    b'The catalogue calls this pattern ""broken waves"".',
    b"A row of fine lines marks the lower edge.",
)
_NOTES = (
    b"Compare the pattern with the neighbouring case.",
    b"A sketch nearby shows the original arrangement.",
    b"Notice the change from a rough to a smooth surface.",
    b"The reverse is visible in the mirror behind the display.",
)


def label():
    return "Museum gallery display loop preflight"


def inputs(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    def choose(options):
        return options[pick(len(options))]

    def record(gallery, exhibit, newline):
        title = choose(_MATERIALS) + b" " + choose(_OBJECTS)
        gap = newline if pick(4) == 0 else b" "
        caption = choose(_DETAILS) + gap + choose(_NOTES)
        return b'G%02d,E%04d,%s,"%s"' % (gallery, exhibit, title, caption)

    # A staff member edits one gallery, expands labels and adds objects.
    newline = choose((b"\n", b"\r\n"))
    rows = [record(1, i, newline) for i in range(1, 35)]
    local = [newline.join(rows)]
    for revision in range(6):
        i = pick(len(rows))
        if revision == 2:
            # An autosave catches the field before its closing quote is restored.
            original = rows[i]
            rows[i] = original[:-1]
            local.append(newline.join(rows))
            rows[i] = original
        rows[i] = rows[i][:-1] + b" " + choose(_NOTES) + b'"'
        local.append(newline.join(rows))
        j = pick(len(rows))
        if newline in rows[j]:
            rows[j] = rows[j].replace(newline, b" ", 1)
        else:
            rows[j] = rows[j].replace(b". ", b"." + newline, 1)
        local.append(newline.join(rows))
        rows.insert(pick(len(rows) + 1), record(1, 35 + revision, newline))
        local.append(newline.join(rows))

    # The same screen is used to check complete exports from other galleries.
    turnover = []
    for gallery in range(2, 22):
        newline = choose((b"\n", b"\r\n"))
        rows = [record(gallery, i + 1, newline) for i in range(24 + pick(28))]
        turnover.append(newline.join(rows) + newline)

    return {"local": (480, tuple(local)), "turnover": (480, tuple(turnover))}


def _decision(limit, unfinished, seconds):
    if unfinished:
        return "finish label", None
    if not seconds:
        return "empty", 0
    return ("split" if seconds > limit else "ready"), seconds


def direct(payload):
    limit, frames = payload
    replies = []
    for doc in frames:
        seconds = quoted = 0
        for line in doc.split(b"\n"):
            if quoted:
                # The preceding LF starts another line on the same card.
                seconds += _CONTINUATION
            elif line and line != b"\r":
                seconds += _CARD
            quoted ^= line.count(b'"') & 1
        replies.append(_decision(limit, quoted, seconds))
    return tuple(replies)


def integrated(engine, payload):
    limit, frames = payload
    # States 0, 1, 2 mean between records, in a record and inside a quote.
    record = bytearray([1]) * 256
    record[10], record[34] = 0, 2
    gap = record.copy()
    gap[13] = 0
    quoted = bytearray([2]) * 256
    quoted[34] = 1
    start_cost = [_CARD] * 256
    start_cost[10] = start_cost[13] = 0
    extra = [0] * 256
    extra[10] = _CONTINUATION
    table = (bytes(gap), bytes(record), bytes(quoted))
    weights = (tuple(start_cost), (0,) * 256, tuple(extra))
    scan = engine.scan(table, weights)

    replies = []
    old = None
    for doc in frames:
        if old is None:
            state, seconds = scan.apply(doc)
        else:
            a, b, p, q = engine.bounds(old, doc)
            state, seconds = scan.edit(a, b, doc[p:q])
        replies.append(_decision(limit, state == 2, seconds))
        old = doc
    return tuple(replies)
