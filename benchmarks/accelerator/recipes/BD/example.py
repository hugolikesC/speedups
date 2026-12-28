"""Choose the three museum jobs needing the most extra staff time."""

from random import Random


_GALLERIES = ("Prints", "Ceramics", "Textiles", "Metalwork")
_JOBS = ("catalogue", "labels", "display")
_OBJECTS = (
    (b"screen print", b"abstract etching", b"colour lithograph"),
    (b"stoneware bowl", b"porcelain vase", b"glazed tile"),
    (b"woven tapestry", b"printed curtain", b"embroidered panel"),
    (b"enamel plaque", b"engraved plate", b"etched copper tray"),
)
_DESIGNS = (
    b"cobalt blue chevrons", b"ochre and black grid", b"interlocking diamonds",
    b"two bands of checks", b"concentric circles", b"diagonal red stripes",
)


def label():
    return "Museum catalogue and gallery staffing shortfalls"


def _gallery(rng, room, edition):
    cards = []
    for i in range(64):
        accession = 1000 * (room + 1) + 100 * edition + i
        flags = bytes(code if rng.randrange(period) == 0 else ord("-")
                      for code, period in zip(b"CLD", (7, 4, 6)))
        text = b"%s | %s | bay %02d, position %02d\n" % (
            rng.choice(_OBJECTS[room]), rng.choice(_DESIGNS), i // 8 + 1, i % 8 + 1)
        cards.append(b"%04d %s | " % (accession, flags) + text)
    return cards


def _revise(rng, cards):
    # Finish one outstanding job on one card and correct a design description.
    open_jobs = [(i, j) for i, row in enumerate(cards)
                 for j in (5, 6, 7) if row[j] != ord("-")]
    if open_jobs:
        i, j = rng.choice(open_jobs)
        row = cards[i]
        cards[i] = row[:j] + b"-" + row[j + 1:]
    i = rng.randrange(len(cards))
    old = cards[i].split(b" | ")[2]
    choices = tuple(design for design in _DESIGNS if design != old)
    cards[i] = cards[i].replace(old, rng.choice(choices))


def inputs(seed):
    rng = Random(seed)

    def meetings(turnover):
        frames = []
        for week in range(10):
            if week == 0 or turnover:
                rooms = [_gallery(rng, i, week) for i in range(len(_GALLERIES))]
                booked = [15 * rng.randrange(8) for _ in rooms for _ in _JOBS]
            schedule = booked.copy()
            if not turnover:
                # A travelling technician can spend an hour in one room each week.
                room = week % len(rooms)
                schedule[room * len(_JOBS) + _JOBS.index("display")] += 60
                if week:
                    _revise(rng, rooms[room - 1])
            documents = tuple(b"".join(cards) for cards in rooms)
            frames.append((documents, tuple(schedule)))
        return tuple(frames)

    return {"local": meetings(False), "turnover": meetings(True)}


def _tickets():
    return tuple(f"{room} {job}" for room in _GALLERIES for job in _JOBS)


def _counts(data):
    # Uppercase letters occur only in the three work flags.
    return data.count(b"C"), data.count(b"L"), data.count(b"D")


def _merge(a, b):
    return a[0] + b[0], a[1] + b[1], a[2] + b[2]


def _minutes(counts):
    edits, labels, displays = counts
    sheets = (labels + 5) // 6
    return 8 * edits, 20 * sheets, 12 * displays + (10 if displays else 0)


def _gap(ticket, read):
    needed, booked = read(ticket)
    return needed - booked


def _blocks(gap):
    return max(0, (gap + 14) // 15)


def direct(payload):
    tickets = _tickets()
    replies = []
    for documents, booked in payload:
        needs = (v for doc in documents for v in _minutes(_counts(doc)))
        scores = [_blocks(n - b) for n, b in zip(needs, booked)]
        best = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:3]
        replies.append(tuple((tickets[i], scores[i]) for i in best if scores[i]))
    return tuple(replies)


def integrated(engine, payload):
    reports = tuple(engine.documents(_counts, _merge).then(_minutes)
                    for _ in _GALLERIES)
    tickets = _tickets()
    leaders = engine.watch(_gap, {}).then(_blocks).top(3)
    replies = []
    for documents, booked in payload:
        needs = tuple(v for report, doc in zip(reports, documents)
                      for v in report.apply(doc))
        fields = dict(zip(tickets, zip(needs, booked)))
        best = leaders.apply(tickets, fields)
        # The ranking returns positions. Render only the positive winners.
        replies.append(tuple((tickets[i], _blocks(needs[i] - booked[i]))
                             for i in best if needs[i] > booked[i]))
    return tuple(replies)
