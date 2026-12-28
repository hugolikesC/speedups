"""Choose work for the next model railway timetable preparation session."""

from operator import itemgetter
from random import Random


_STATIONS = ("Copper Junction", "Tin Wharf", "Mill Road", "Birch Street",
             "Kiln Hill", "Quarry Yard", "Paper Halt", "Loop End")
_CALLS = (188, 106, 86, 72, 54, 46, 34, 32)
_SERVICES = ("MIXED GOODS", "LOCAL", "SHUTTLE", "EXPRESS", "PARCELS", "EMPTY STOCK")
_DUTIES = ("Assign platforms", "Print A", "Print B", "Print C")
_LIMIT = 4


def label():
    return "Model railway platform assignments and station labels"


def _station(rng, volume):
    times = sorted(rng.sample(range(6 * 60, 22 * 60), volume))
    calls = []
    for number, minute in enumerate(times, 1):
        prefix = f"{minute // 60:02d}:{minute % 60:02d}  R{number:03d}  "
        mark = "?" if rng.random() < 0.035 else rng.choice("abc")
        calls.append((prefix, mark, rng.choice(_SERVICES)))
    sheets = [rng.randint(0, volume // 16) for _ in range(3)]
    return calls, sheets


def _edit(rng, calls, sheets):
    if rng.randrange(4) == 0:
        sheets[rng.randrange(3)] += 1
        return
    index = rng.randrange(len(calls))
    if rng.randrange(2):
        # Resolve the earliest open call if there is one.
        index = next((i for i, row in enumerate(calls) if row[1] == "?"), index)
    prefix, old, service = calls[index]
    calls[index] = prefix, rng.choice("abc".replace(old, "")), service


def _snapshot(calls, sheets):
    text = "".join(f"{prefix}{mark}  {service}\n" for prefix, mark, service in calls)
    return text.encode("ascii"), tuple(sheets)


def _sessions(rng, turnover):
    frames = []
    for step in range(14):
        if step == 0 or turnover:
            plans = [_station(rng, volume) for volume in _CALLS]
        else:
            for plan in rng.choices(plans, weights=_CALLS, k=2):
                _edit(rng, *plan)
        frames.append(tuple(_snapshot(*plan) for plan in plans))
    return _STATIONS, tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _sessions(rng, False), "turnover": _sessions(rng, True)}


def _scan(data):
    # Reserved single bytes occur only in the platform column.
    return data.count(b"?"), data.count(b"a"), data.count(b"b"), data.count(b"c")


def _merge(left, right):
    return tuple(a + b for a, b in zip(left, right))


def _requirements(counts):
    pending, a, b, c = counts
    return pending, (a + 5) // 6, (b + 5) // 6, (c + 5) // 6


def _work(task, read):
    station, duty = task
    units = read(station)[duty]
    if duty and units:
        units = max(0, units - read(station + "/stock")[duty - 1])
    return duty == 0, units


def _minutes(work):
    assigning, units = work
    if not units:
        return 0
    return 2 * units if assigning else 2 + units


def direct(payload):
    stations, frames = payload
    replies = []
    for frame in frames:
        jobs = []
        for station, (data, stock) in zip(stations, frame):
            need = _requirements(_scan(data))
            if need[0]:
                jobs.append((station, _DUTIES[0], need[0], 2 * need[0]))
            for duty, ready in enumerate(stock, 1):
                missing = need[duty] - ready
                if missing > 0:
                    jobs.append((station, _DUTIES[duty], missing, 2 + missing))
        jobs.sort(key=itemgetter(3), reverse=True)
        replies.append(tuple(jobs[:_LIMIT]))
    return tuple(replies)


def integrated(engine, payload):
    stations, frames = payload
    books = tuple(engine.documents(_scan, _merge).then(_requirements) for _ in stations)
    tasks = tuple((station, duty) for station in stations for duty in range(4))
    queue = engine.watch(_work, {}).then(_minutes).top(_LIMIT)
    replies = []
    for frame in frames:
        fields = {}
        for station, book, (data, stock) in zip(stations, books, frame):
            fields[station] = book.apply(data)
            fields[station + "/stock"] = stock

        # The ranking returns positions. Read back just their job details.
        jobs = []
        for position in queue.apply(tasks, fields):
            task = tasks[position]
            work = _work(task, fields.__getitem__)
            if work[1]:
                station, duty = task
                jobs.append((station, _DUTIES[duty], work[1], _minutes(work)))
        replies.append(tuple(jobs))
    return tuple(replies)
