"""Preview museum gallery screens from complete staff catalogue exports."""

from random import Random


def label():
    return "Museum catalogue edits and gallery display previews"


_EVENTS = (b"Summer fair", b"Canal festival", b"Book market", b"Jazz weekend",
           b"Winter games", b"Harbour races", b"Design show", b"Film week")
_MEDIA = (b"Linocut", b"Screen print", b"Lithograph", b"Woodcut")
_PAPERS = (b"cream paper", b"grey card", b"white paper", b"blue paper")
_NOTES = (b"A red border frames the lettering.", b"Two arrows point to the date.",
          b"A striped banner runs across the top.", b"The title follows an arc.",
          b"The venue is printed in the margin.", b"A black circle marks the date.")


def _selection(rng, n, m, turnover):
    def exhibit():
        title = b"%s %d" % (rng.choice(_EVENTS), rng.randrange(1950, 2000))
        short = b"%s on %s." % (rng.choice(_MEDIA), rng.choice(_PAPERS))
        detail = short + b" " + rng.choice(_NOTES) if rng.randrange(3) else b""
        return title, short, detail

    def display():
        target = b"%d" % rng.randrange(n) if rng.randrange(10) else b""
        return target, rng.choice((b"short", b"detail"))

    frames = []
    for step in range(16):
        if not step or turnover:
            posters = [exhibit() for _ in range(n)]
            screens = [display() for _ in range(m)]
        elif step % 4 == 1:
            target = screens[rng.randrange(12)][0]
            i = int(target) if target else rng.randrange(n)
            title, short, detail = posters[i]
            new_detail = b"" if detail else short + b" " + rng.choice(_NOTES)
            posters[i] = title, short, new_detail
        elif step % 4 == 2:
            screens[rng.randrange(12)] = display()
        elif step % 4 == 3:
            i = rng.randrange(12)
            target, mode = screens[i]
            screens[i] = target, b"short" if mode == b"detail" else b"detail"

        rows = [b"gallery-sheet-v1"]
        rows.extend(b"exhibit\t%d\t%s\t%s\t%s" % (i, *row) for i, row in enumerate(posters))
        rows.extend(b"display\t%d\t%s\t%s" % (i, *row) for i, row in enumerate(screens))
        # Proof a wall of screens and a separately selected close-up.
        wall = rng.randrange(m // 12) if turnover else 0
        requests = tuple(range(12 * wall, 12 * wall + 12)) + (rng.randrange(m),)
        frames.append((b"\n".join(rows) + b"\n", requests))
    return (n, m), tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _selection(rng, 104, 48, False),
            "turnover": _selection(rng, 104, 48, True)}


def direct(payload):
    (n, _), frames = payload
    replies = []
    for snapshot, requests in frames:
        rows = snapshot.split(b"\n")
        previews = []
        for slot in requests:
            _, _, target, mode = rows[1 + n + slot].split(b"\t")
            if not target:
                previews.append(b"")
                continue
            _, _, title, short, detail = rows[1 + int(target)].split(b"\t")
            caption = detail if mode == b"detail" and detail else short
            previews.append(title + b"\n" + caption)
        replies.append(tuple(previews))
    return tuple(replies)


def _scan(data):
    # Only rows between two line feeds have both boundaries confirmed.
    lines = data.split(b"\n")
    if len(lines) == 1:
        return data, (), None
    values = tuple(field for row in lines[1:-1] for field in row.split(b"\t")[2:])
    return lines[0], values, lines[-1]


def _merge(left, right):
    head, a, tail = left
    first, b, last = right
    if tail is None:
        return head + first, b, last
    if last is None:
        return head, a, tail + first
    joined = tuple((tail + first).split(b"\t")[2:])
    return head, a + joined + b, last


def integrated(engine, payload):
    (n, m), frames = payload
    documents = engine.documents(_scan, _merge)
    screen_base = 2 * n

    def compute(q, read, ask):
        if q < n:  # Short label.
            return read(3 * q) + b"\n" + read(3 * q + 1)
        if q < screen_base:  # Detailed label with a short fallback.
            i = q - n
            detail = read(3 * i + 2)
            if detail:
                return read(3 * i) + b"\n" + detail
            return ask(i)
        offset = 3 * n + 2 * (q - screen_base)
        target = read(offset)
        if not target:
            return b""
        return ask(int(target) + (n if read(offset + 1) == b"detail" else 0))

    replies = []
    previous = None
    for snapshot, requests in frames:
        _, fields, _ = documents.apply(snapshot)
        edits = {}
        if previous is None:
            queries = engine.queries(fields, screen_base + m, compute)
        elif fields != previous:
            edits = {i: value for i, value in enumerate(fields) if value != previous[i]}
        previous = fields
        questions = tuple(screen_base + slot for slot in requests)
        replies.append(queries.apply(edits, questions))
    return tuple(replies)
