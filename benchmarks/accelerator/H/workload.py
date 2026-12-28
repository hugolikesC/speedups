"""Daily work orders for service rounds at campgrounds."""

from operator import itemgetter
from random import Random


def label():
    return "Campground daily service staffing"


def _wash(campers, visitors, late):
    return 1 + min(4, (campers + visitors) // 80) + late


def _kitchen(campers, late):
    return min(4, (campers + 59) // 60) + late if campers else 0


def _picnic(visitors):
    return min(4, (visitors + 34) // 35)


def score(item, read):
    """Staff minutes for one facility. An item ends in kind and two minute digits."""
    park, detail = divmod(item, 1000)
    kind, minutes = divmod(detail, 100)
    suffix = "_" + str(park)
    if not read("open" + suffix):
        return 0
    if kind == 1:
        rounds = _wash(read("campers" + suffix), read("visitors" + suffix), read("late"))
    elif kind == 2:
        if not read("kitchen" + suffix):
            return 0
        rounds = _kitchen(read("campers" + suffix), read("late"))
    else:
        rounds = _picnic(read("visitors" + suffix))
    return rounds * minutes


def post(value):
    """Round each facility's total up to staffed quarter hours."""
    return (value + 14) // 15


def _curves():
    # For r rounds, every r-th entry of the minute table gives post(r*d).
    minute = b"\0" + b"".join(bytes((q,))*15 for q in range(1, post(6*99) + 1))
    return (bytes(100),) + tuple(minute[:100*r:r] for r in range(1, 7))


def special(payload):
    """Maintain the projected roster by the three service frequencies per park."""
    initial, frames = payload
    values = dict(initial)
    parks, owner = {}, {}
    for field in values:
        if field.startswith("open_"):
            suffix = field[4:]
            start = int(suffix[1:]) * 1000 + 100
            fields = field, "campers"+suffix, "visitors"+suffix, "kitchen"+suffix
            parks[start] = fields
            for key in fields:
                owner[key] = start

    curves = _curves()
    table = bytearray(max(parks) + 300)
    dirty = parks.copy()
    profiles = {}
    previous = None
    answers = []
    for changes, items in frames:
        for key, value in changes:
            if values[key] == value:
                continue
            values[key] = value
            if key == "late":
                dirty.update(parks)
            else:
                start = owner[key]
                dirty[start] = parks[start]

        changed = False
        late = values["late"]
        for start, (opened, guests, day, cook) in dirty.items():
            if values[opened]:
                c, v = values[guests], values[day]
                rates = (_wash(c, v, late), _kitchen(c, late) if values[cook] else 0,
                         _picnic(v))
            else:
                rates = (0, 0, 0)
            if profiles.get(start) != rates:
                profiles[start] = rates
                a, b, d = rates
                table[start:start+300] = curves[a] + curves[b] + curves[d]
                changed = True
        dirty.clear()

        if items != previous:
            gather = itemgetter(*items)
            previous = items
            changed = True
        if changed:
            result = gather(table)
        answers.append(result)
    return tuple(answers)


def _roster(rng, parks):
    route = []
    for park in parks:
        # One entry per facility. Equal work estimates can occur at many stops.
        for kind, low, high, shortest, longest in ((1, 12, 16, 8, 46),
                                                    (2, 5, 8, 12, 50),
                                                    (3, 11, 17, 4, 22)):
            base = park * 1000 + kind * 100
            for _ in range(rng.randint(low, high)):
                route.append(base + rng.randint(shortest, longest))
    return route


def _stream(rng, daily):
    parks = sorted(rng.sample(range(1, 31), 6))
    live = {"late": 0}
    for p in parks:
        live[f"open_{p}"] = 1
        live[f"campers_{p}"] = rng.randint(50, 225)
        live[f"visitors_{p}"] = rng.randint(10, 125)
        live[f"kitchen_{p}"] = 1
    initial = tuple(live.items())
    frames = []
    route = _roster(rng, parks)
    for turn in range(30):
        edits = {}
        if turn and daily:
            # A new operating day, with revised loads and different work orders.
            edits["late"] = rng.randrange(2)
            for p in parks:
                edits[f"campers_{p}"] = rng.randint(0, 320)
                edits[f"visitors_{p}"] = rng.randint(0, 165)
                for gate in ("open", "kitchen"):
                    if rng.randrange(9) == 0:
                        key = f"{gate}_{p}"
                        edits[key] = 1 - live[key]
            route = _roster(rng, parks)
            rng.shuffle(route)
        elif turn:
            # Corrections to a single day's plan, including temporary closures.
            if turn in (7, 24):
                edits["late"] = 1 - live["late"]
            elif turn in (10, 16):
                edits[f"open_{parks[1]}"] = int(turn == 16)
            elif turn in (13, 20):
                edits[f"kitchen_{parks[3]}"] = int(turn == 20)
            elif turn % 6:
                key = rng.choice(("campers_", "visitors_")) + str(rng.choice(parks))
                edits[key] = max(0, live[key] + rng.randint(-24, 24))
            if turn % 9 == 0:
                pos = rng.randrange(len(route) - 7)
                route[pos:pos+8] = reversed(route[pos:pos+8])
        live.update(edits)
        frames.append((tuple(edits.items()), tuple(route)))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _stream(rng, False), "adverse": _stream(rng, True)}
