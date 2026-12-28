"""Project the hosts of basketball fixtures from editable play-by-play logs."""

from random import Random


def label():
    return "Basketball play-in scores and next-round venues"


def _play(rng, quarter, left):
    side = rng.choice("HA")
    action = rng.choice("112222233MMMRRFT")
    return f"Q{quarter} {left // 60:02}:{left % 60:02} {side}{action}\n".encode("ascii")


def _stream(rng, bulk):
    live = 12 if bulk else 3
    setup, starts, fourth = [], [], []
    for i in range(20):
        prefix = b"".join(_play(rng, q, t) for q in (1, 2, 3)
                          for t in sorted(rng.sample(range(600), 56), reverse=True))
        times = rng.sample(range(250, 600), 29) if i < live else rng.sample(range(600), 56)
        tail = b"".join(_play(rng, 4, t) for t in sorted(times, reverse=True))
        starts.append(len(prefix))
        fourth.append(tail)
        book = prefix + tail + (b"" if i < live else b"!")
        setup.append((f"H{i}", f"A{i}", f"Seed{i}", 540 + 90 * (i % 5),
                      f"Court {2*i}", f"Court {2*i+1}", book))

    frames = []
    for turn in range(25):
        edits = []
        for i in range(live):
            old = fourth[i]
            if turn < 24 and rng.randrange(6) == 0:
                # Correct the last action while keeping its side marker.
                start, stop = len(old) - 2, len(old) - 1
                patch = rng.choice((b"2", b"3", b"M"))
            else:
                start = stop = len(old)
                patch = _play(rng, 4, 240 - 10 * turn)
                if turn == 24:
                    patch += b"!"
            fourth[i] = old[:start] + patch + old[stop:]
            if bulk:
                # A remote desk resends its whole current quarter on every sync.
                start, stop, patch = 0, len(old), fourth[i]
            edits.append((i, starts[i] + start, starts[i] + stop, patch))
        tips = tuple((i, 540 + 15 * rng.randrange(30))
                     for i in rng.sample(range(len(setup)), 4 if bulk else 1))
        sites = tuple((rng.choice(setup[i][:2]), f"Annex {rng.randrange(8)}")
                      for i in rng.sample(range(len(setup)), 5 if bulk else 1))
        frames.append((tuple(edits), tips, sites))
    return tuple(setup), tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}


def _tally(book):
    count = book.count
    margin = (count(b"H1") - count(b"A1")
              + 2 * (count(b"H2") - count(b"A2"))
              + 3 * (count(b"H3") - count(b"A3")))
    return margin, book.endswith(b"!")


def direct(payload):
    setup, frames = payload
    books = [row[-1] for row in setup]
    results = [_tally(book) for book in books]
    tips = [row[3] for row in setup]
    sites = {row[j]: row[4 + j] for row in setup for j in (0, 1)}
    replies = []
    for edits, times, courts in frames:
        for i, begin, end, patch in edits:
            book = books[i]
            books[i] = book[:begin] + patch + book[end:]
            results[i] = _tally(books[i])
        for i, minute in times:
            tips[i] = minute
        sites.update(courts)
        cards = []
        for i, row in enumerate(setup):
            margin, closed = results[i]
            host = row[0] if margin > 0 else row[1] if margin < 0 else None
            cards.append((i, margin, closed, tips[i], row[2], host,
                          sites[host] if host is not None else None))
        replies.append(tuple(cards))
    return tuple(replies)


def _rules():
    # States are other, home marker, away marker, and closing marker.
    states = {ord("H"): 1, ord("A"): 2, ord("!"): 3}
    row = bytes(states.get(b, 0) for b in range(256))
    scores = {ord(c): int(c) for c in "123"}
    points = tuple(scores.get(b, 0) for b in range(256))
    zero = (0,) * 256
    return (row,) * 4, (zero, points, tuple(-p for p in points), zero)


def _card(row, read):
    i, home, away, visitor = row
    margin, closed = read(f"score:{i}")
    host = home if margin > 0 else away if margin < 0 else None
    court = read(f"court:{host}") if host is not None else None
    return i, margin, closed, read(f"tip:{i}"), visitor, host, court


def integrated(engine, payload):
    setup, frames = payload
    table, weights = _rules()
    scans, rows, fields = [], [], {}
    for i, (home, away, visitor, tip, home_site, away_site, book) in enumerate(setup):
        scan = engine.scan(table, weights)
        state, margin = scan.apply(book)
        scans.append(scan)
        fields[f"score:{i}"] = (margin, state == 3)
        fields[f"tip:{i}"] = tip
        fields[f"court:{home}"] = home_site
        fields[f"court:{away}"] = away_site
        rows.append((i, home, away, visitor))
    rows = tuple(rows)
    board = engine.watch(_card, fields)
    replies = []
    for edits, times, courts in frames:
        changes = {}
        for i, begin, end, patch in edits:
            state, margin = scans[i].edit(begin, end, patch)
            changes[f"score:{i}"] = (margin, state == 3)
        for i, minute in times:
            changes[f"tip:{i}"] = minute
        for club, site in courts:
            changes[f"court:{club}"] = site
        replies.append(board.apply(rows, changes))
    return tuple(replies)
