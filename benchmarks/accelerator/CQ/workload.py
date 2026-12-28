"""Estimate completion slots for proposed additions to furniture assembly queues."""

from random import Random


# A station's staffing, queue release and parts availability fields.
_STATIONS = (
    ("frame_crew", "frame_free", "frame_kit"),
    ("drawer_crew", "drawer_free", "drawer_kit"),
    ("shelf_crew", "shelf_free", "shelf_kit"),
    ("door_crew", "door_free", "door_kit"),
    ("leg_crew", "leg_free", "leg_kit"),
    ("trim_crew", "trim_free", "trim_kit"),
    ("fitting_crew", "fitting_free", "fitting_kit"),
    ("seat_crew", "seat_free", "seat_kit"),
)
_USUAL_UNITS = (
    (12, 16, 20, 24), (6, 8, 10, 12), (4, 6, 8, 12), (6, 9, 12, 18),
    (4, 5, 8, 10), (5, 8, 12, 16), (3, 4, 6, 8), (10, 15, 18, 24),
)


def label():
    return "Custom furniture assembly estimates"


def score(item, read):
    crew_key, free_key, kit_key = _STATIONS[item // 32]
    crew = read(crew_key)
    ready = read(kit_key)
    if crew:
        free = read(free_key)
    else:
        crew = read("relief_crew")
        free = read("relief_free")
        ready += read("cart_minutes")
    labor = 5 * (item % 32 + 1)
    return max(ready, free) + (labor + crew - 1) // crew


def post(value):
    return (value + 14) // 15


def _ticket(draw, custom):
    station = draw(8)
    if custom or draw(5) == 0:
        units = 1 + draw(32)
    else:
        units = _USUAL_UNITS[station][draw(4)]
    return station * 32 + units - 1


def _revise(items, draw, custom):
    # Keep the order desk's other proposals in their existing positions.
    for _ in range(10 + draw(12) if custom else 1 + draw(5)):
        index = draw(len(items))
        if draw(3) == 0:
            items[index] = _ticket(draw, custom)
        else:
            station, size = divmod(items[index], 32)
            change = (1, 2, -1, -2)[draw(4)]
            size = size + change if 0 <= size + change < 32 else size - change
            items[index] = 32 * station + size


def _ordinary(draw):
    away = draw(8)
    state = {}
    for index, (crew, free, kit) in enumerate(_STATIONS):
        state[crew] = 0 if index == away else 1 + draw(3)
        state[free] = (8 + draw(68)) * 5
        state[kit] = draw(53) * 5
    state.update(relief_crew=2, relief_free=(15 + draw(35)) * 5, cart_minutes=10)
    initial = tuple(state.items())
    items = [_ticket(draw, False) for _ in range(160 + draw(33))]
    frames = [((), tuple(items))]
    for turn in range(1, 32):
        _revise(items, draw, False)
        if turn % 8 == 0:
            # Resume one station and reassign another to the relief queue.
            other = (away + 1 + draw(7)) % 8
            changes = ((_STATIONS[away][0], 1 + draw(3)), (_STATIONS[other][0], 0))
            away = other
        elif turn % 5 == 0:
            items.append(_ticket(draw, False))
            changes = ()
        else:
            index = draw(9)
            key = "relief_free" if index == 8 else _STATIONS[index][1 + draw(2)]
            delta = (-20, -10, -5, 5, 10, 15, 30)[draw(7)]
            changes = ((key, max(0, state[key] + delta)),)
        state.update(changes)
        frames.append((changes, tuple(items)))
    return initial, tuple(frames)


def _staffing(draw, backlogs):
    # Reassign the same pool of staff. The relief team absorbs the
    # committed work of the three stations left without a local crew.
    roster = [0, 0, 0, 1, 1, 2, 2, 3]
    for i in range(len(roster) - 1, 0, -1):
        j = draw(i + 1)
        roster[i], roster[j] = roster[j], roster[i]
    plan = {}
    shared = backlogs[-1]
    for (crew, free, _), workers, labor in zip(_STATIONS, roster, backlogs):
        plan[crew] = workers
        if workers:
            plan[free] = (labor + workers - 1) // workers
        else:
            plan[free] = 0
            shared += labor
    plan["relief_free"] = (shared + 1) // 2
    return plan


def _adverse(draw):
    backlogs = tuple(5 * (18 + draw(60)) for _ in range(9))
    state = _staffing(draw, backlogs)
    for _, _, kit in _STATIONS:
        state[kit] = 5 * draw(45)
    state.update(relief_crew=2, cart_minutes=15)
    initial = tuple(state.items())
    items = [_ticket(draw, True) for _ in range(160 + draw(33))]
    frames = [((), tuple(items))]
    for _ in range(27):
        _revise(items, draw, True)
        plan = _staffing(draw, backlogs)
        changes = tuple((key, value) for key, value in plan.items() if state[key] != value)
        state.update(changes)
        frames.append((changes, tuple(items)))
    return initial, tuple(frames)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    return {"ordinary": _ordinary(draw), "adverse": _adverse(draw)}


def _ramp(crew):
    # Slot numbers repeated once for each five-minute unit the team can
    # complete in a quarter hour. The largest permitted slot is 109.
    slots = bytes(range(1, 110))
    stride = 3 * crew
    ramp = bytearray(stride * len(slots))
    for offset in range(stride):
        ramp[offset::stride] = slots
    return ramp


def special(payload):
    initial, frames = payload
    state = dict(initial)
    owners = {name: i for i, fields in enumerate(_STATIONS) for name in fields}
    rows = range(len(_STATIONS))
    ramps = {}
    positions = [None] * len(_STATIONS)
    translation = bytearray(256)
    replies = []

    for changes, items in frames:
        state.update(changes)
        if not replies or len(changes) >= len(rows):
            dirty = rows
        else:
            dirty = {}
            shared = False
            for name, _ in changes:
                family = owners.get(name)
                if family is None:
                    shared = True
                else:
                    dirty[family] = None
            if shared:
                for i, (crew_key, _, _) in enumerate(_STATIONS):
                    if not state[crew_key]:
                        dirty[i] = None

        for i in dirty:
            crew_key, free_key, kit_key = _STATIONS[i]
            crew = state[crew_key]
            ready = state[kit_key]
            if crew:
                start = max(ready, state[free_key])
            else:
                crew = state["relief_crew"]
                start = max(ready + state["cart_minutes"], state["relief_free"])

            offset = (start * crew + 4) // 5
            key = crew, offset
            if positions[i] != key:
                positions[i] = key
                ramp = ramps.get(crew)
                if ramp is None:
                    ramp = ramps[crew] = _ramp(crew)
                translation[32 * i:32 * i + 32] = ramp[offset:offset + 32]

        replies.append(tuple(bytes(items).translate(translation)))
    return tuple(replies)
