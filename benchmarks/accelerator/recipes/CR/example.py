"""Prepare print packets for the service desks of a public library."""

import re
from random import Random


_ORDER = rb"\bOPEN (SHELF|HOLD|ROOM) x([1-9][0-9]{0,2})\n"


def label():
    return "Library shelf labels hold slips and room signs"


def inputs(seed):
    draw = Random(seed).random
    serial = 0

    def pick(n):
        return int(draw() * n)

    def ticket(status):
        nonlocal serial
        serial += 1
        kind, maximum = ((b"SHELF", 36), (b"HOLD", 15), (b"ROOM", 3))[pick(3)]
        return serial, status, kind, 1 + pick(maximum)

    def ledgers():
        return [[ticket(b"OPEN" if pick(4) else b"DONE") for _ in range(16)]
                for _ in range(10)]

    def snapshot(desks):
        return tuple(b"".join(b"Q%05d | %s %s x%d\n" % row for row in desk)
                     for desk in desks)

    desks = ledgers()
    local = [snapshot(desks)]
    for _ in range(19):
        desk = desks[pick(len(desks))]
        slot = pick(len(desk))
        number, status, kind, qty = desk[slot]
        if status == b"DONE":
            desk[slot] = ticket(b"OPEN")
        elif pick(2):
            desk[slot] = number, b"DONE", kind, qty
        else:
            desk[slot] = number, status, kind, qty + 1
        local.append(snapshot(desks))

    return {"local": tuple(local),
            "turnover": tuple(snapshot(ledgers()) for _ in range(20))}


def _quantities(records):
    labels = holds = rooms = 0
    for kind, quantity in records:
        if kind == b"SHELF":
            labels += int(quantity)
        elif kind == b"HOLD":
            holds += int(quantity)
        else:
            rooms += int(quantity)
    return labels, holds, rooms


def _label_sheets(labels):
    return (labels + 23) // 24


def _slip_sheets(holds):
    return (holds + 3) // 4


def _plain_sheets(slips, rooms):
    return slips + 2 * rooms


def _pouches(adhesive, plain):
    return (adhesive + plain + 19) // 20


def _totes(pouches):
    return (pouches + 7) // 8


def direct(payload):
    find = re.compile(_ORDER).findall
    replies = []
    for docs in payload:
        packs = []
        adhesive = paper = bags = 0
        for doc in docs:
            labels, holds, rooms = _quantities(find(doc))
            a = _label_sheets(labels)
            p = _plain_sheets(_slip_sheets(holds), rooms)
            b = _pouches(a, p)
            packs.append((a, p, b))
            adhesive += a
            paper += p
            bags += b
        replies.append((tuple(packs), (adhesive, paper, _totes(bags))))
    return tuple(replies)


def _from_hits(hits):
    return _quantities((hit.values[1], hit.values[2]) for hit in hits)


def _sum(*amounts):
    return sum(amounts)


def _unpack(flat):
    return tuple(zip(flat[3::3], flat[4::3], flat[5::3])), flat[:3]


def integrated(engine, payload):
    search = engine.search(_ORDER)
    graph = engine.graph()
    frames = iter(payload)
    previous = search.apply(next(frames))
    sources = []
    targets = []
    for hits in previous:
        refs = tuple(graph.input(n) for n in _from_hits(hits))
        sources.append(refs)
        labels, holds, rooms = refs
        adhesive = graph.call(_label_sheets, labels)
        slips = graph.call(_slip_sheets, holds)
        plain = graph.call(_plain_sheets, slips, rooms)
        packets = graph.call(_pouches, adhesive, plain)
        targets.extend((adhesive, plain, packets))

    labels_total = graph.call(_sum, *targets[::3])
    paper_total = graph.call(_sum, *targets[1::3])
    bags_total = graph.call(_sum, *targets[2::3])
    totes = graph.call(_totes, bags_total)
    plan = graph.compile(labels_total, paper_total, totes, *targets)
    replies = [_unpack(plan.apply({}))]

    for docs in frames:
        current = search.apply(docs)
        changes = {}
        for refs, before, after in zip(sources, previous, current):
            if before != after:
                changes.update(zip(refs, _from_hits(after)))
        replies.append(_unpack(plan.apply(changes)))
        previous = current
    return tuple(replies)
