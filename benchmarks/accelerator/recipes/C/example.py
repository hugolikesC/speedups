"""Plan paper for print runs as the shop revises its catalogue proofs."""

from itertools import repeat
from random import Random


_HEADER = b"%%Page: "
_INKS = (b"Bottle green", b"Burnt orange", b"Cobalt", b"Lilac", b"Ochre", b"Lake blue")
_STOCKS = (b"laid cream", b"satin white", b"natural linen", b"smooth ivory")


def label():
    return "Print shop sheet plans for revised catalogue proofs"


def _plan(ticket, read):
    proof, copies, finish = ticket
    pages = read(proof)
    if pages == 0:
        return "empty", 0, 0
    if finish == "booklet":
        sheets = (pages + 3) // 4
        if sheets > read("fold_limit"):
            return "review", 0, 0
        slots = 4
        spare = read("booklet_spare")
    elif finish == "duplex" and pages > 1:
        sheets = (pages + 1) // 2
        slots = 2
        spare = read("duplex_spare")
    else:
        finish = "single"
        sheets = pages
        slots = 1
        spare = read("single_spare")
    return finish, sheets * copies + spare, (slots * sheets - pages) * copies


def _count(document):
    return document.count(b"\n" + _HEADER) + int(document.startswith(_HEADER))


def direct(payload):
    (proofs, settings), frames = payload
    documents = dict(proofs)
    fields = dict(settings)
    fields.update((name, _count(doc)) for name, doc in proofs)
    read = fields.__getitem__
    replies = []
    for name, begin, end, insert, changes, tickets in frames:
        old = documents[name]
        current = documents[name] = old[:begin] + insert + old[end:]
        fields.update(changes)
        pages = fields[name] = _count(current)
        plans = tuple(map(_plan, tickets, repeat(read)))
        replies.append((name, pages, plans))
    return tuple(replies)


def _machine():
    # State i has matched i header bytes starting exactly at a line boundary.
    # The last state ignores the rest of the line. LF always returns to zero.
    width = len(_HEADER)
    fallback = bytearray([width]) * 256
    fallback[10] = 0
    table = []
    for i, byte in enumerate(_HEADER):
        row = fallback.copy()
        row[byte] = i + 1
        table.append(bytes(row))
    table.append(bytes(fallback))
    zero = (0,) * 256
    finish = tuple(int(b == _HEADER[-1]) for b in range(256))
    return tuple(table), (zero,) * (width - 1) + (finish, zero)


def integrated(engine, payload):
    (proofs, settings), frames = payload
    table, weights = _machine()
    scans = {}
    fields = dict(settings)
    for name, doc in proofs:
        scan = scans[name] = engine.scan(table, weights)
        fields[name] = scan.apply(doc)[1]
    planner = engine.watch(_plan, fields)
    replies = []
    for name, begin, end, insert, changes, tickets in frames:
        pages = scans[name].edit(begin, end, insert)[1]
        patch = dict(changes)
        patch[name] = pages
        replies.append((name, pages, planner.apply(tickets, patch)))
    return tuple(replies)


def _proof(rng):
    rows = []
    for page in range(1, rng.randint(10, 16) + 1):
        rows.append(_HEADER + b"Swatches %02d\n" % page)
        for sample in range(1, 13):
            rows.append(b"%02d-%02d | %s, %s, %d gsm\n" % (
                page, sample, rng.choice(_INKS), rng.choice(_STOCKS),
                rng.choice((100, 120, 160, 180))))
    return b"".join(rows)


def _correction(rng, doc, pagination):
    if pagination:
        # Comment or restore a page break without changing the header itself.
        commented = doc.find(b"# " + _HEADER)
        if commented != -1:
            return commented, commented + 2, b""
        first = doc.index(b"\n") + 1
        at = doc.find(_HEADER, rng.randrange(first, len(doc)))
        if at == -1:
            at = doc.index(_HEADER, first)
        return at, at, b"# "
    at = doc.find(b" | ", rng.randrange(len(doc)))
    if at == -1:
        at = doc.index(b" | ")
    at += 3
    end = doc.index(b",", at)
    ink = rng.choice(tuple(x for x in _INKS if x != doc[at:end]))
    return at, end, ink


def _tickets(rng, proofs):
    tickets = []
    for name, _ in proofs:
        tickets.extend(((name, 1, "single"),
                        (name, rng.choice((10, 20, 30)), "duplex"),
                        (name, rng.choice((20, 25, 50)), "booklet"),
                        (name, rng.choice((75, 100, 150)), "booklet")))
    rng.shuffle(tickets)
    return tuple(tickets)


def _stream(rng, turnover):
    proofs = tuple((f"P{i}", _proof(rng)) for i in range(8))
    settings = (("fold_limit", 3), ("single_spare", 1),
                ("duplex_spare", 2), ("booklet_spare", 3))
    documents = dict(proofs)
    names = tuple(documents)
    focus = rng.choice(names)
    frames = []
    for revision in range(18):
        name = rng.choice(names) if turnover or rng.randrange(3) == 0 else focus
        old = documents[name]
        if turnover:
            begin, end, insert = 0, len(old), _proof(rng)
        else:
            begin, end, insert = _correction(rng, old, revision % 3 == 1)
        documents[name] = old[:begin] + insert + old[end:]
        changes = ()
        if turnover or revision % 5 == 4:
            field = rng.choice(settings)[0]
            value = rng.randint(2, 5) if field == "fold_limit" else rng.randint(0, 4)
            changes = ((field, value),)
        if turnover or revision == 0:
            tickets = _tickets(rng, proofs)
        frames.append((name, begin, end, insert, changes, tickets))
    return (proofs, settings), tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}
