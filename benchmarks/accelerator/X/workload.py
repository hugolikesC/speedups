"""Prioritize room assignments needing extra setup at a community hall."""

from random import Random


_ROOM_FIELDS = tuple((f"limit_{r}", f"reset_{r}", f"chairs_{r}", f"tables_{r}",
                      f"screen_{r}") for r in range(12))


def label():
    return "Community hall room changeover review"


def k():
    return 12


def score(item, read):
    """Return minutes over the changeover allowance, or 60 for a blocked job."""
    room = _ROOM_FIELDS[(item >> 4) & 15]
    people = item >> 11
    if people > read(room[0]):
        return 60
    minutes = read(room[1])
    layout = (item >> 9) & 3
    if layout:
        extra = people - read(room[2])
        if extra > 0:
            minutes += ((extra + 5) // 6) * read("chair_trip")
        if layout >= 2:
            needed = (people + 3) // 4 if layout == 2 else (people + 1) // 2
            missing = needed - read(room[3])
            if missing > 0:
                minutes += missing * read("table_move")
    if item & 256 and not read(room[4]):
        delay = read("mobile_screen")
        if delay < 0:
            return 60
        minutes += delay
    return minutes - 5 * (item & 15)


def post(value):
    """Report extra five-minute blocks, capped at the one-hour review band."""
    if value <= 0:
        return 0
    return min(12, (value + 4) // 5)


def _blocks(profile, room, trip, move, delivery):
    # The largest gap is 15 blocks. A blocked assignment stays in band 12.
    limit, reset, chairs, tables, screen, _ = room
    people = profile >> 7
    if people > limit:
        return 27
    layout = (profile >> 5) & 3
    if layout and people > chairs:
        reset += (people - chairs + 5) // 6 * trip
    if layout >= 2:
        need = (people + 3) // 4 if layout == 2 else (people + 1) // 2
        if need > tables:
            reset += (need - tables) * move
    if profile & 16 and not screen:
        if delivery < 0:
            return 27
        reset += delivery
    return (reset + 4) // 5


def _page(bands):
    limit = k()
    groups = [[] for _ in range(13)]
    for position, band in enumerate(bands):
        groups[band].append(position)
    page = []
    for group in reversed(groups):
        page.extend(group[:limit - len(page)])
        if len(page) == limit:
            break
    return tuple(page)


def special(payload):
    initial, frames = payload
    state = dict(initial)
    rooms = [None] * len(_ROOM_FIELDS)
    previous = ()
    bands = []
    answers = []
    for changes, items in frames:
        dirty = set()
        for field, value in changes:
            if state[field] == value:
                continue
            state[field] = value
            if field == "mobile_screen":
                dirty.update(r for r, f in enumerate(_ROOM_FIELDS) if not state[f[4]])
            elif field == "chair_trip":
                dirty.update(r for r, f in enumerate(_ROOM_FIELDS) if state[f[0]] > state[f[2]])
            elif field == "table_move":
                dirty.update(r for r, f in enumerate(_ROOM_FIELDS) if state[f[0]] > 2 * state[f[3]])
            else:
                dirty.add(int(field.rsplit("_", 1)[1]))

        if not answers:
            dirty.update(range(len(rooms)))
        elif not dirty and items == previous:
            answers.append(page)
            continue
        for r in dirty:
            rooms[r] = tuple(state[key] for key in _ROOM_FIELDS[r]) + ({},)
        trip, move, delivery = state["chair_trip"], state["table_move"], state["mobile_screen"]

        # A replacement changes only its position, even for repeated items.
        resize = len(items) != len(previous)
        rerank = resize
        if resize:
            bands = [0] * len(items)
        else:
            last = page[-1]
            cutoff = bands[last]
        for i, item in enumerate(items):
            r = (item >> 4) & 15
            if not resize and item == previous[i] and r not in dirty:
                continue
            profile = item >> 4
            room = rooms[r]
            cache = room[5]
            blocks = cache.get(profile)
            if blocks is None:
                blocks = cache[profile] = _blocks(profile, room, trip, move, delivery)
            remaining = blocks - (item & 15)
            band = 0 if remaining <= 0 else 12 if remaining >= 12 else remaining
            old = bands[i]
            if old != band:
                if not rerank:
                    best = max(old, band)
                    rerank = best > cutoff or (best == cutoff and i <= last)
                bands[i] = band
        if rerank:
            page = _page(bands)
        answers.append(page)
        previous = items
    return tuple(answers)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def generate(festival):
        limits = [24 + 6 * pick(11) for _ in _ROOM_FIELDS]
        initial = [("chair_trip", 3), ("table_move", 2), ("mobile_screen", 12)]
        for fields, limit in zip(_ROOM_FIELDS, limits):
            values = (limit, 4 + pick(9), 6 * pick(1 + limit // 6),
                      pick(1 + limit // 4), pick(2))
            initial.extend(zip(fields, values))

        def booking():
            room = pick(len(limits))
            people = 4 + pick(limits[room] - 3)
            layout = pick(4)
            projection = pick(2)
            gap = pick(7) if festival else 1 + pick(8)
            return people << 11 | layout << 9 | projection << 8 | room << 4 | gap

        frames = []
        if festival:
            # An event fair tries different allocations and crew arrangements.
            for day in range(32):
                changes = [("chair_trip", 2 + pick(3)), ("table_move", 1 + pick(3)),
                           ("mobile_screen", 6 + pick(16))]
                for r in range(day % 2, len(limits), 2):
                    fields = _ROOM_FIELDS[r]
                    changes.append((fields[2], 6 * pick(1 + limits[r] // 6)))
                    changes.append((fields[3], pick(1 + limits[r] // 4)))
                items = tuple(booking() for _ in range(144 + pick(81)))
                frames.append((tuple(changes), items))
        else:
            # Four weeks of recurring activities plus occasional one-off bookings.
            weekly = [booking() for _ in range(48)]
            board = [item if week == 0 or pick(4) else booking()
                     for week in range(4) for item in weekly]
            for step in range(32):
                changes = []
                if step and step % 3:
                    r = pick(len(limits))
                    column = 1 + pick(4)
                    value = (4 + pick(9), 6 * pick(1 + limits[r] // 6),
                             pick(1 + limits[r] // 4), pick(2))[column - 1]
                    changes.append((_ROOM_FIELDS[r][column], value))
                if step in (10, 12):
                    changes.append(("mobile_screen", -1 if step == 10 else 12))
                if step and step % 9:
                    for _ in range(3 + pick(6)):
                        i = pick(len(board))
                        old = board[i]
                        change = pick(4)
                        if change == 0:
                            board[i] = booking()
                        elif change == 1:
                            board[i] = (old & ~15) | pick(10)
                        elif change == 2:
                            board[i] = old ^ 256
                        else:
                            people = min(127, max(1, (old >> 11) + pick(13) - 6))
                            board[i] = (people << 11) | (old & 2047)
                frames.append((tuple(changes), tuple(board)))
        return tuple(initial), tuple(frames)

    return {"ordinary": generate(False), "adverse": generate(True)}
