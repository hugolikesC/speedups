"""Earliest feasible movements on one factory cart's published shift schedule."""

from operator import itemgetter
from random import Random


def label():
    return ('Find pickup and delivery times on a circulating factory cart',
            'Route damaged totes through a twice-per-shift exchange stop')


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    # Station numbers are equipment codes, independent of their route order.
    codes = list(range(1, 256))
    for i in range(29):
        j = i + draw(len(codes) - i)
        codes[i], codes[j] = codes[j], codes[i]
    main, sidings, exchange = codes[:24], codes[24:28], codes[28]

    # Four sections of six regular calls. The cart serves one siding per
    # circuit and visits the exchange on two staffed rounds.
    staffed = (11 + draw(5), 35 + draw(5))
    schedule = []
    seconds = 0
    for lap in range(52):
        for section in range(4):
            for station in main[section * 6:section * 6 + 6]:
                seconds += 13 + draw(13)
                schedule.append((station, seconds))
            if section == lap % 4:
                seconds += 32 + draw(16)
                schedule.append((sidings[section], seconds))
        if lap in staffed:
            seconds += 60 + draw(30)
            schedule.append((exchange, seconds))
        seconds += 20 + draw(15)
    rows = tuple(schedule)

    def movement(swap):
        # Releases refer to scheduled call numbers, not wall-clock times.
        release = draw(len(rows))
        origin = draw(len(main))
        dest = draw(len(main) + len(sidings) - 1)
        if dest >= origin:
            dest += 1
        pickup, delivery = main[origin], codes[dest]
        route = (pickup, exchange, delivery) if swap else (pickup, delivery)
        return release, route

    ordinary = tuple(movement(False) for _ in range(64))
    exceptions = tuple(movement(True) for _ in range(10))
    return {'ordinary': ('transcript', rows, ordinary),
            'adverse': ('transcript', rows, exceptions)}


def special(payload):
    """Extract station codes once. Search only the suffix for each next stop."""
    kind, rows, queries = payload
    if kind != 'transcript':
        raise ValueError('expected an ordered stop search')
    get_code = itemgetter(0)
    try:
        codes = bytes(map(get_code, rows))
    except (TypeError, ValueError, OverflowError):
        # Keep exact key comparisons for names and wider integer identifiers.
        codes = tuple(map(get_code, rows))

    locate = codes.index
    answers = []
    for release, route in queries:
        times = []
        start = release
        try:
            for stop in route:
                pos = locate(stop, start)
                times.append(rows[pos][1])
                start = pos + 1
        except (ValueError, TypeError, OverflowError):
            # An out-of-alphabet station is absent from a packed schedule.
            answers.append(())
        else:
            answers.append(tuple(times))
    return tuple(answers)
