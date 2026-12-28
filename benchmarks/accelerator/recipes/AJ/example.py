"""Weekend departure cards for two-platform stations on model railway loops."""

from itertools import chain
from random import Random


_UNIT = 1 << 16


def label():
    return "Model railway platform cards"


def inputs(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def row(service, day, minutes, number):
        cars = (b"green coaches", b"silver railcar", b"blue coaches", b"red railcar")[pick(4)]
        return b"%s %s %02d:%02d | run %03d | %s | trainset no. %02d\n" % (
            service, day, minutes // 60, minutes % 60, number, cars, 1 + pick(18))

    def timetable():
        lines = [b"# L local, E express, - withdrawn\n"]
        for day in (b"Sat", b"Sun"):
            for i in range(96):
                kind = (b"L", b"L", b"L", b"E", b"E", b"-")[pick(6)]
                lines.append(row(kind, day, 480 + i * 6, i + 1))
        return b"".join(lines)

    def stations(loop):
        return tuple((loop + " " + place, 1 + pick(2), pick(3))
                     for place in ("Gate", "Mill", "Hill", "Bridge", "Pond", "Shed"))

    loops = ("Bramble", "Copper", "Pebble", "Juniper")
    setup = tuple((timetable(), stations(loop)) for loop in loops)
    local = []
    for route, (sheet, stops) in enumerate(setup):
        # Revise a listed service, then append a draft and commit it.
        lines = sheet.splitlines(keepends=True)
        eligible = [j for j, line in enumerate(lines) if line[:2] in (b"L ", b"E ")]
        j = eligible[pick(len(eligible))] if eligible else 1
        offset = sum(map(len, lines[:j]))
        minutes = 480 + (j - 1) % 96 * 6 + 1
        new_time = b"%02d:%02d" % divmod(minutes, 60)
        swap = b"E" if lines[j].startswith(b"L ") else b"L"
        i = pick(len(stops))
        name, platform, express = stops[i]
        renamed = (name + " Halt", platform, express)
        moved = (renamed[0], 3 - platform, express)
        extra = row(b"E", b"Sun", 1080 + pick(15), 97)[:-1]
        end = len(sheet)
        local.extend((
            (route, offset + 6, offset + 11, new_time, ()),
            (route, offset, offset + 1, swap, ((i, renamed),)),
            (route, end, end, extra, ()),
            (route, end + len(extra), end + len(extra), b"\n", ((i, moved),)),
            (route, offset, offset, b"# ", ()),
            (route, offset, offset + 2, b"", ()),
        ))

    # Each import replaces one complete loop plan and its platform roster.
    turnover = []
    sizes = [len(sheet) for sheet, _ in setup]
    for _ in range(16):
        route = pick(len(loops))
        sheet = timetable()
        assignments = tuple(enumerate(stations(loops[route])))
        turnover.append((route, 0, sizes[route], sheet, assignments))
        sizes[route] = len(sheet)
    return {"local": (setup, tuple(local)), "turnover": (setup, tuple(turnover))}


def _cards(sheet, stops):
    end = sheet.rfind(b"\n") + 1
    local = sheet.count(b"\nL ", 0, end) + sheet.startswith(b"L ", 0, end)
    express = sheet.count(b"\nE ", 0, end) + sheet.startswith(b"E ", 0, end)
    draft_l = sheet.startswith(b"L ", end)
    draft_e = sheet.startswith(b"E ", end)
    cards = []
    for name, lp, ep in stops:
        for p in (1, 2):
            total = (local if p == lp else 0) + (express if p == ep else 0)
            draft = (p == lp and draft_l) or (p == ep and draft_e)
            cards.append((name, p, total, draft))
    return tuple(cards)


def direct(payload):
    setup, frames = payload
    sheets = [doc for doc, _ in setup]
    stops = [list(group) for _, group in setup]
    cards = [_cards(doc, group) for doc, group in setup]
    replies = []
    for route, begin, end, text, changes in frames:
        old = sheets[route]
        sheets[route] = old[:begin] + text + old[end:]
        for i, record in changes:
            stops[route][i] = record
        cards[route] = _cards(sheets[route], stops[route])
        replies.append(tuple(chain.from_iterable(cards)))
    return tuple(replies)


def _rules():
    # 0 at line start, 1 or 2 after L or E, 3 ignored, 4 or 5 live.
    table = [bytearray([max(3, s)]) * 256 for s in range(6)]
    for row in table:
        row[10] = 0
    table[0][ord("L")] = 1
    table[0][ord("E")] = 2
    table[1][32] = 4
    table[2][32] = 5
    weights = [[0] * 256 for _ in table]
    weights[4][10] = 1
    weights[5][10] = _UNIT
    return tuple(map(bytes, table)), tuple(map(tuple, weights))


def _counts(result):
    state, packed = result
    return (packed % _UNIT, state == 4), (packed // _UNIT, state == 5)


def _card(item, read):
    station, platform, local_key, express_key = item
    label, lp, ep = read(station)
    total, draft = read(local_key) if lp == platform else (0, False)
    if ep == platform:
        count, pending = read(express_key)
        total += count
        draft = draft or pending
    return label, platform, total, draft


def integrated(engine, payload):
    setup, frames = payload
    table, weights = _rules()
    fields, scans, cards = {}, [], []
    for route, (sheet, stops) in enumerate(setup):
        scanner = engine.scan(table, weights)
        scans.append(scanner)
        local, express = f"L{route}", f"E{route}"
        fields[local], fields[express] = _counts(scanner.apply(sheet))
        for i, record in enumerate(stops):
            station = f"S{route}_{i}"
            fields[station] = record
            for p in (1, 2):
                cards.append((station, p, local, express))
    program = engine.watch(_card, fields)
    items = tuple(cards)
    replies = []
    for route, begin, end, text, changes in frames:
        changed = {f"S{route}_{i}": record for i, record in changes}
        result = scans[route].edit(begin, end, text)
        changed[f"L{route}"], changed[f"E{route}"] = _counts(result)
        replies.append(program.apply(items, changed))
    return tuple(replies)
