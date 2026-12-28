"""Pick four departure signs to proofread before a model railway session."""

from random import Random


_STATIONS = (
    (b"ORCHARD CROSSING", b"ORCHARD"), (b"FERRY LANDING", b"FERRY"),
    (b"PINE GROVE", b"PINE"), (b"KILN ROAD", b"KILN RD"),
    (b"WEST MEADOW", b"W MEADOW"), (b"BIRCH JUNCTION", b"BIRCH JCT"),
    (b"COPPER MINE", b"MINE"), (b"OLD GRANARY", b"GRANARY"),
    (b"CHALK CUTTING", b"CUTTING"), (b"QUARRY SIDING", b"QUARRY"),
    (b"HARBOUR WALL", b"HARBOUR"), (b"UPPER VILLAGE", b"VILLAGE"),
    (b"WATER MILL", b"MILL"), (b"CANAL WHARF", b"WHARF"),
    (b"FOREST HALT", b"FOREST"), (b"MARKET SQUARE", b"MARKET SQ"),
)
# Advance in dots, including one blank column after each character.
_PITCH = bytes(3 if c in b" I:" else 7 if c in b"MW" else 6 for c in range(256))
_REVIEW = 4


def label():
    return "Proofread model railway departure signs"


def _session(draw, turnover):
    def pick(n):
        return int(draw() * n)

    def pattern():
        end = pick(len(_STATIONS))
        via = None if pick(3) == 0 else (end + 1 + pick(len(_STATIONS) - 1)) % len(_STATIONS)
        return end, via

    def trip(i, base):
        return base + 6 * i + pick(5) - 2, pick(12), pick(6)

    def bay(i):
        return b"%d%s" % (i + 1, (b"", b"A", b"B")[pick(3)])

    names = tuple(long_name for long_name, _ in _STATIONS)
    bays = tuple(bay(i) for i in range(6))
    routes = tuple(pattern() for _ in range(12))
    timetable = tuple(trip(i, 480) for i in range(96))
    setup = names, bays, routes, timetable
    frames = [((), (), (), ())]
    short = [False] * len(names)
    for revision in range(1, 20):
        aliases = platforms = patterns = trains = ()
        if turnover:
            base = 420 + 15 * pick(9)
            aliases = tuple((i, short_name if pick(3) == 0 else None)
                            for i, (_, short_name) in enumerate(_STATIONS))
            platforms = tuple((i, bay(i)) for i in range(len(bays)))
            patterns = tuple((i, pattern()) for i in range(len(routes)))
            trains = tuple((i, trip(i, base)) for i in range(len(timetable)))
        elif revision % 5 == 0:
            i = pick(len(bays))
            platforms = ((i, bay(i)),)
        elif revision % 5 == 1:
            i = pick(len(names))
            short[i] = not short[i]
            aliases = ((i, _STATIONS[i][1] if short[i] else None),)
        elif revision % 5 == 3:
            patterns = ((pick(len(routes)), pattern()),)
        else:
            i = pick(len(timetable))
            trains = ((i, trip(i, 480)),)
        frames.append((aliases, platforms, patterns, trains))
    return setup, tuple(frames)


def inputs(seed):
    draw = Random(seed).random
    return {"local": _session(draw, False), "turnover": _session(draw, True)}


def _line(minute, route, platform):
    return b"%02d:%02d %s P%s" % (minute // 60, minute % 60, route, platform)


def _width(line):
    return sum(line.translate(_PITCH)) - 1


def _steps(dots):
    return max(0, (dots - 128 + 7) // 8)


def direct(payload):
    (names, bays, routes, timetable), frames = payload
    labels = list(names)
    platforms, patterns, trains = list(bays), list(routes), list(timetable)
    answers = []
    for aliases, bay_edits, pattern_edits, trip_edits in frames:
        for i, short in aliases:
            labels[i] = names[i] if short is None else short
        for i, bay in bay_edits:
            platforms[i] = bay
        for i, pattern in pattern_edits:
            patterns[i] = pattern
        for i, trip in trip_edits:
            trains[i] = trip

        texts = [labels[end] if via is None else labels[end] + b" VIA " + labels[via]
                 for end, via in patterns]
        lines = [_line(minute, texts[route], platforms[bay]) for minute, route, bay in trains]
        order = sorted(range(len(lines)), key=lambda i: _steps(_width(lines[i])), reverse=True)
        answers.append(tuple((i, lines[i]) for i in order[:_REVIEW]))
    return tuple(answers)


def integrated(engine, payload):
    (names, bays, routes, timetable), frames = payload
    stations = len(names)
    bay_base = 2 * stations
    route_base = bay_base + len(bays)
    train_base = route_base + 2 * len(routes)
    initial = (names + (None,) * stations + bays
               + tuple(field for record in routes + timetable for field in record))

    # Question order is station label, route caption, complete departure sign.
    first_train = stations + len(routes)
    count = first_train + len(timetable)

    def compute(q, read, ask):
        if q < stations:
            short = read(stations + q)
            return read(q) if short is None else short
        if q < first_train:
            pos = route_base + 2 * (q - stations)
            end = ask(read(pos))
            via = read(pos + 1)
            return end if via is None else end + b" VIA " + ask(via)
        pos = train_base + 3 * (q - first_train)
        return _line(read(pos), ask(stations + read(pos + 1)), read(bay_base + read(pos + 2)))

    signs = engine.queries(initial, count, compute)
    departures = tuple(range(first_train, count))
    review = engine.map(_width).then(_steps).top(_REVIEW)
    answers = []
    for aliases, bay_edits, pattern_edits, trip_edits in frames:
        edits = {stations + i: short for i, short in aliases}
        for i, bay in bay_edits:
            edits[bay_base + i] = bay
        for i, (end, via) in pattern_edits:
            pos = route_base + 2 * i
            edits[pos] = end
            edits[pos + 1] = via
        for i, (minute, route, bay) in trip_edits:
            pos = train_base + 3 * i
            edits[pos] = minute
            edits[pos + 1] = route
            edits[pos + 2] = bay
        lines = signs.apply(edits, departures)
        positions = review.apply(lines)
        answers.append(tuple((i, lines[i]) for i in positions))
    return tuple(answers)
