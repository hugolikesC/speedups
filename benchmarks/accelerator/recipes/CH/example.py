"""Publish a local futsal league's fixture board from complete schedule exports."""

from random import Random


def label():
    return "League fixtures - venue notices and final scores"


def _season(rng, rounds):
    # Each division plays five consecutive games on one court per weekend.
    divisions = [rng.sample(range(1, 11), 10) for _ in range(10)]
    weeks = []
    for week in range(rounds):
        courts = rng.sample(range(10), 10)
        games = []
        for slot in range(5):
            kickoff = f"W{week + 1:02} Sat {12 + slot}:00"
            for group, teams in enumerate(divisions):
                home, away = teams[slot], teams[-1 - slot]
                if (week // 9 + slot) % 2:
                    home, away = away, home
                code = chr(65 + group)
                pairing = f"{code}{home:02} v {code}{away:02}"
                games.append([pairing, "-", str(courts[group]), kickoff])
        weeks.append(games)
        for teams in divisions:
            teams.insert(1, teams.pop())
    return weeks


def _finish(rng, games):
    for row in games:
        if row[1] == "-":
            row[1] = f"{rng.randrange(9)}-{rng.randrange(9)}"


def _feed(rng, rolling):
    weeks = _season(rng, 18 if rolling else 7)
    pending = rng.randrange(10)
    frames = []
    for refresh in range(12):
        start = refresh if rolling else 0
        if rolling or refresh == 0:
            _finish(rng, weeks[start])
        played = rng.randrange(11, 40) if rolling else refresh * 50 // 12
        _finish(rng, weeks[start + 1][:played])

        # Revise a future booking. Keep simultaneous games on distinct courts.
        future = weeks[start + rng.randrange(2, 7)]
        if refresh % 2:
            game = rng.choice(future)
            game[3] = game[3].replace("Sat", "Sun")
        else:
            slot = rng.randrange(5) * 10
            a, b = rng.sample(future[slot:slot + 10], 2)
            a[2], b[2] = b[2], a[2]

        lines = ["10"]
        for court in range(10):
            hold = court == pending and 3 <= refresh < 6
            state = "pending" if hold else "open"
            lines.append(f"{state}|Hall {court // 2 + 1} court {court % 2 + 1}")
        lines.extend("|".join(row) for week in weeks[start:start + 7] for row in week)
        frames.append(("\n".join(lines) + "\n").encode("ascii"))
    return tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _feed(rng, False), "turnover": _feed(rng, True)}


def direct(payload):
    replies = []
    for data in payload:
        lines = iter(data.splitlines())
        courts = []
        for _ in range(int(next(lines))):
            state, name = next(lines).split(b"|")
            courts.append(name if state == b"open" else None)
        board = []
        for line in lines:
            teams, result, court, slot = line.split(b"|")
            if result != b"-":
                notice = teams + b" final " + result
            else:
                name = courts[int(court)]
                if name is None:
                    notice = teams + b" venue pending"
                else:
                    notice = teams + b" " + slot + b" at " + name
            board.append(notice)
        replies.append(tuple(board))
    return tuple(replies)


def _scan(data):
    # Only fields between two line breaks are complete inside a fragment.
    head, newline, rest = data.partition(b"\n")
    if not newline:
        return head, (), None
    body, another, tail = rest.rpartition(b"\n")
    fields = tuple(body.replace(b"\n", b"|").split(b"|")) if another else ()
    return head, fields, tail


def _merge(left, right):
    head, fields, tail = left
    first, more, last = right
    if tail is None:
        return head + first, more, last
    if last is None:
        return head, fields, tail + first
    joined = tuple((tail + first).split(b"|"))
    return head, fields + joined + more, last


def integrated(engine, payload):
    documents = engine.documents(_scan, _merge)
    snapshots = iter(payload)
    header, previous, _ = documents.apply(next(snapshots))
    courts = int(header)
    count = courts + (len(previous) - 2 * courts) // 4
    requests = tuple(range(courts, count))

    def compute(q, read, ask):
        if q < courts:
            return read(2 * q + 1) if read(2 * q) == b"open" else None
        i = 2 * courts + 4 * (q - courts)
        teams = read(i)
        result = read(i + 1)
        if result != b"-":
            return teams + b" final " + result
        name = ask(int(read(i + 2)))
        if name is None:
            return teams + b" venue pending"
        return teams + b" " + read(i + 3) + b" at " + name

    board = engine.queries(previous, count, compute)
    replies = [board.apply({}, requests)]
    for data in snapshots:
        _, current, _ = documents.apply(data)
        edits = {i: value for i, value in enumerate(current) if previous[i] != value}
        replies.append(board.apply(edits, requests))
        previous = current
    return tuple(replies)
