"""Refresh departure cards for a model railway club from complete timetable exports."""

from random import Random


def label():
    return "Model railway departure cards from timetable snapshots"


def inputs(seed):
    rng = Random(seed)
    names = ("Alder Beck", "Bay Mill", "Cliff Road", "Dock End", "East Quay",
             "Fern Vale", "Gorse Bank", "High Fell", "Ivy Cross", "Jetty Halt",
             "Kiln Lane", "Lower Wharf", "Marsh End", "North Dock", "Oak Hill",
             "Pine Works", "Quarry Road", "Reed Junction", "South Park",
             "Tin Works", "Upper Siding", "Vale Town", "West Pier", "Yew Gate")
    stations, departures, page = 20, 320, 40

    def service(i):
        minute = 360 + 3 * i + rng.randrange(3)
        start = rng.randrange(stations)
        end = (start + rng.choice((-3, -1, 1, 3))) % stations
        override = rng.randint(1, 3) if rng.randrange(4) == 0 else ""
        return f"{minute // 60:02d}:{minute % 60:02d}", start, end, override

    def stream(turnover):
        frames = []
        for step in range(20):
            if not step or turnover:
                labels = rng.sample(names, len(names))
                defaults = [rng.randint(1, 3) for _ in range(stations)]
                trips = [service(i) for i in range(departures)]
                first = rng.randrange(departures - page + 1)
            elif step % 5 == 0:
                first = min(first + page, departures - page)
            else:
                i = first + rng.randrange(page)
                time, start, end, override = trips[i]
                if step % 5 == 1:
                    defaults[start] = defaults[start] % 3 + 1
                elif step % 5 == 2:
                    platform = "" if override else defaults[start]
                    trips[i] = time, start, end, platform
                elif step % 5 == 3:
                    spare = rng.randrange(stations, len(labels))
                    labels[end], labels[spare] = labels[spare], labels[end]
                else:
                    trips[i] = service(i)
            rows = [f"{stations}|{departures}"]
            rows.extend(f"{labels[j]}|{p}" for j, p in enumerate(defaults))
            rows.extend(f"{t}|{a}|{b}|{p}" for t, a, b, p in trips)
            data = "\n".join(rows).encode("ascii")
            frames.append((data, tuple(range(first, first + page))))
        return tuple(frames)

    return {"local": stream(False), "turnover": stream(True)}


def direct(payload):
    replies = []
    for data, requests in payload:
        fields = data.replace(b"\n", b"|").split(b"|")
        base = 2 + 2 * int(fields[0])
        names = [s.upper() for s in fields[2:base:2]]
        platforms = fields[3:base:2]
        cards = []
        for trip in requests:
            i = base + 4 * trip
            start = int(fields[i + 1])
            end = int(fields[i + 2])
            platform = fields[i + 3] or platforms[start]
            cards.append(b"%s %s P%s -> %s" % (fields[i], names[start], platform, names[end]))
        replies.append(tuple(cards))
    return tuple(replies)


def _scan(data):
    # Both separators end a field. Preserve empty override slots.
    return tuple(data.replace(b"\n", b"|").split(b"|"))


def _merge(left, right):
    # The cut can fall anywhere, even within a label or a time.
    return left[:-1] + (left[-1] + right[0],) + right[1:]


def _questions(stations):
    def compute(q, read, ask):
        if q < stations:
            return read(2 + 2 * q).upper()
        if q < 2 * stations:
            station = q - stations
            return ask(station) + b" P" + read(3 + 2 * station)

        i = 2 + 2 * stations + 4 * (q - 2 * stations)
        start = int(read(i + 1))
        override = read(i + 3)
        if override:
            origin = ask(start) + b" P" + override
        else:
            origin = ask(stations + start)
        return read(i) + b" " + origin + b" -> " + ask(int(read(i + 2)))

    return compute


def integrated(engine, payload):
    document = engine.documents(_scan, _merge)
    previous = None
    replies = []
    for data, requests in payload:
        fields = document.apply(data)
        if previous is None:
            stations, trips = int(fields[0]), int(fields[1])
            offset = 2 * stations
            queries = engine.queries(fields, offset + trips, _questions(stations))
            edits = {}
        elif previous == fields:
            edits = {}
        else:
            edits = {i: new for i, (old, new) in enumerate(zip(previous, fields)) if old != new}
        previous = fields
        replies.append(queries.apply(edits, tuple(offset + trip for trip in requests)))
    return tuple(replies)
