"""Plan a garden exhibition route and the pooled sign print run."""

import re
from operator import sub
from random import Random


_LINE = rb"(?m)^EXHIBIT ([A-Z][A-Z -]{0,39}) \| qty=([0-9]{1,2}) pitch=([1-9][0-9]{1,2})cm\r?$"
_SHORT = 16
_COMPACT = 8
_WIDE = 4


def label():
    return "Garden exhibit stands and printed signs"


def inputs(seed):
    rng = Random(seed)
    lengths = tuple(rng.randrange(900, 1601, 25) for _ in range(12))
    slots = tuple(rng.randint(4, 7) for _ in lengths)

    def booking():
        first = rng.choice((b"AMBER", b"BLUE", b"MOSAIC", b"SILVER", b"TWILIGHT", b"GOLDEN"))
        last = rng.choice((b"WALK", b"STEPS", b"GARDEN ARCH", b"COURTYARD", b"UPPER TERRACE"))
        return first + b" " + last, rng.randint(1, 9), rng.choice((30, 35, 40, 45, 50, 60, 75))

    def slate():
        return [[booking() for _ in range(n)] for n in slots]

    def documents(sections):
        return tuple(
            b"Garden installation list / section %02d\n" % i
            + b"".join(b"EXHIBIT %s | qty=%d pitch=%dcm\n" % row for row in rows)
            for i, rows in enumerate(sections, 1)
        )

    draft = slate()
    local = [documents(draft)]
    for _ in range(19):
        section = rng.choice(draft)
        pos = rng.randrange(len(section))
        title, count, pitch = section[pos]
        if rng.randrange(3):
            delta = -1 if count and rng.randrange(2) else 1
            section[pos] = title, count + delta, pitch
        else:
            section[pos] = booking()
        local.append(documents(draft))
    turnover = tuple(documents(slate()) for _ in range(20))
    return {"local": (lengths, tuple(local)), "turnover": (lengths, turnover)}


def _sheets(cards, per_sheet):
    return (cards + per_sheet - 1) // per_sheet


def direct(payload):
    lengths, frames = payload
    find = re.compile(_LINE).findall
    answers = []
    for documents in frames:
        sections = []
        compact = wide = 0
        for space, document in zip(lengths, documents):
            rows = []
            for title, quantity, width in find(document):
                wanted, pitch = int(quantity), int(width)
                placed = min(wanted, space // pitch)
                space -= placed * pitch
                rows.append((title, placed, wanted - placed))
                if len(title) <= _SHORT:
                    compact += placed
                else:
                    wide += placed
            sections.append((tuple(rows), space))
        answers.append((tuple(sections), _sheets(compact, _COMPACT), _sheets(wide, _WIDE)))
    return tuple(answers)


def _place(space, wanted, pitch):
    return min(wanted, space // pitch)


def _remaining(space, placed, pitch):
    return space - placed * pitch


def _compact(title, placed):
    return placed if len(title) <= _SHORT else 0


def _sum(*counts):
    return sum(counts)


def _fields(hit):
    _, title, quantity, width = hit.values
    return title, int(quantity), int(width)


def _compile(graph, lengths, matches):
    refs, targets, cards, small = [], [], [], []
    for length, section in zip(lengths, matches):
        space = graph.input(length)
        handles = []
        for hit in section:
            row = tuple(map(graph.input, _fields(hit)))
            handles.append(row)
            title, wanted, pitch = row
            placed = graph.call(_place, space, wanted, pitch)
            held = graph.call(sub, wanted, placed)
            space = graph.call(_remaining, space, placed, pitch)
            cards.append(placed)
            small.append(graph.call(_compact, title, placed))
            targets.extend((title, placed, held))
        refs.append(handles)
        targets.append(space)
    compact = graph.call(_sum, *small)
    wide = graph.call(sub, graph.call(_sum, *cards), compact)
    targets.append(graph.call(_sheets, compact, graph.input(_COMPACT)))
    targets.append(graph.call(_sheets, wide, graph.input(_WIDE)))
    return graph.compile(*targets), refs


def _reply(values, sizes):
    stream = iter(values)
    sections = []
    for size in sizes:
        rows = tuple((next(stream), next(stream), next(stream)) for _ in range(size))
        sections.append((rows, next(stream)))
    return tuple(sections), next(stream), next(stream)


def integrated(engine, payload):
    lengths, frames = payload
    search = engine.search(_LINE)
    previous = sizes = None
    answers = []
    for documents in frames:
        matches = search.apply(documents)
        shape = tuple(map(len, matches))
        edits = {}
        if shape != sizes:
            runner, refs = _compile(engine.graph(), lengths, matches)
            sizes = shape
        else:
            for old, new, handles in zip(previous, matches, refs):
                if old == new:
                    continue
                for before, after, row in zip(old, new, handles):
                    if before.values != after.values:
                        edits.update(zip(row, _fields(after)))
        answers.append(_reply(runner.apply(edits), sizes))
        previous = matches
    return tuple(answers)
