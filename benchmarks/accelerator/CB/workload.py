"""Rebuild a tabletop tile game's turn history after score sheet edits."""

from operator import itemgetter
from random import Random


def label():
    return "Tabletop tile game score sheet replay"


def score(item, read):
    seat, stop = divmod(item, 16)
    column = chr(65 + seat)
    tokens = previous = 0
    for turn in range(stop + 1):
        row = str(turn)
        tile = read(column + row)
        if tile:
            tokens += 1 + (tile == previous) + (tile == read("T" + row))
        previous = tile
    return tokens


def post(value):
    return value // 3


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def sheet(turns):
        records = []
        for turn in range(16):
            number = str(turn)
            records.append(("T" + number, 1 + pick(4)))
            for seat in "ABCDEF":
                tile = 1 + pick(4) if turn < turns and pick(10) else 0
                records.append((seat + number, tile))
        return tuple(records)

    def line(turn):
        return tuple(16 * seat + turn for seat in range(6))

    def timeline(turns):
        return tuple(item for t in range(turns) for item in line(t))

    initial = sheet(16)
    original = dict(initial)
    history = timeline(16)
    reviews = []
    # Select each turn, preview a single alternative and restore the record.
    for turn in range(16):
        items = line(15) + line(turn) + history
        row = str(turn)
        banner = original["T" + row]
        if pick(4) == 0:
            key = "T" + row
            alternative = 1 + (banner + pick(3)) % 4
        else:
            key = "ABCDEF"[pick(6)] + row
            alternative = banner if original[key] != banner else 0
        reviews.append(((), items))
        reviews.append((((key, alternative),), items))
        reviews.append((((key, original[key]),), items))

    # Reuse the display for a succession of independently played games.
    loaded = sheet(16)
    previous = dict(loaded)
    archive = []
    for _ in range(40):
        turns = 12 + pick(5)
        incoming = sheet(turns)
        changes = tuple((key, value) for key, value in incoming if previous[key] != value)
        previous = dict(incoming)
        archive.append((changes, line(turns - 1) + timeline(turns)))
    return {"ordinary": (initial, tuple(reviews)), "adverse": (loaded, tuple(archive))}


def special(payload):
    """Repair affected prefix totals and project them into the current view."""
    initial, frames = payload
    turns = sum(key[0] == "T" for key, _ in initial)
    seats = len(initial) // turns - 1
    columns = [bytearray(turns) for _ in range(seats + 1)]
    banner = columns[seats]
    positions = {}
    for key, value in initial:
        seat = seats if key[0] == "T" else ord(key[0]) - 65
        turn = int(key[1:])
        columns[seat][turn] = value
        positions[key] = seat, turn

    totals = bytearray(16 * seats)
    points = bytearray(16 * seats)
    answers = []
    old_items = None
    for changes, items in frames:
        # The first frame and large imports get a single complete fold.
        rebuild = not answers or 2 * len(changes) >= len(initial)
        if rebuild:
            for key, value in changes:
                seat, turn = positions[key]
                columns[seat][turn] = value
            first = [0] * seats
            last = [turns - 1] * seats
        else:
            first = [turns] * seats
            last = [-1] * seats
            for key, value in changes:
                seat, turn = positions[key]
                old = columns[seat][turn]
                if old == value:
                    continue
                columns[seat][turn] = value
                if seat < seats:
                    if turn < first[seat]:
                        first[seat] = turn
                    if turn > last[seat]:
                        last[seat] = turn
                else:
                    # Only tiles matching one of the two banners can be affected.
                    # A tile edited in this same batch has its own repair mark.
                    for player in range(seats):
                        tile = columns[player][turn]
                        if tile == old or tile == value:
                            if turn < first[player]:
                                first[player] = turn
                            if turn > last[player]:
                                last[player] = turn

        visible_change = False
        for seat, begin in enumerate(first):
            if begin == turns:
                continue
            base = 16 * seat
            tiles = columns[seat]
            tokens = totals[base + begin - 1] if begin else 0
            previous = tiles[begin - 1] if begin else 0
            for turn in range(begin, turns):
                tile = tiles[turn]
                if tile:
                    tokens += 1 + (tile == previous) + (tile == banner[turn])
                previous = tile
                index = base + turn
                if tokens == totals[index]:
                    # Past the last edit, the previous tile now agrees too.
                    if turn > last[seat]:
                        break
                    continue
                totals[index] = tokens
                award = tokens // 3
                if points[index] != award:
                    points[index] = award
                    visible_change = True

        if items != old_items:
            select = itemgetter(*items)
            old_items = items
        elif not visible_change:
            answers.append(answers[-1])
            continue
        answers.append(select(points))
    return tuple(answers)
