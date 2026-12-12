"""A city programme board with local class edits and shared registration notices."""
import json
import random


_CENTRES = ("West Pier", "Arts Annex", "South Market", "Élan Centre",
            "North Hill", "Canal House", "Old Mill", "Civic Hall")
_TITLES = (
    "Botanical drawing", "Poetry in translation", "Café conversation",
    "Bookbinding", "Street photography", "Printmaking", "Mending denim",
    "Watercolour landscapes", "Writing dialogue", "Wheel pottery",
    "Folk singing", "Jazz piano", "Baking bread", "Collage & colour",
    'Film club: "City at Night"', "Garden design", "Family history",
)
_DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat")
_SESSIONS = 12
_FIELDS = 6
_BLOCK = 4 + _SESSIONS * _FIELDS


def _footer(centre, access, bulletin):
    line = f"{centre} · {access}"
    return line if bulletin is None else line + "\n" + bulletin


def _pause(reason):
    return None if reason is None else "Bookings paused — " + reason


def _price(fee, grant):
    net = fee - grant
    if net <= 0:
        return "Free"
    return f"${net // 100}.{net % 100:02d}"


def _places(capacity, booked):
    left = capacity - booked
    if left <= 0:
        return "Waitlist open"
    return "1 seat left" if left == 1 else f"{left} seats left"


def _registration(price, places, pause):
    return pause if pause is not None else f"{price} · {places}"


def _notice(title, time, room, registration, footer):
    return f"{title}\n{time} · {room}\n{registration}\n{footer}"


def _graph(initial):
    nodes, targets = [], []

    def add(fn, *parents):
        slot = len(initial) + len(nodes)
        nodes.append((fn, parents))
        return slot

    for base in range(1, len(initial), _BLOCK):
        footer = add(_footer, base, base + 1, 0)
        pause = add(_pause, base + 3)
        for i in range(base + 4, base + _BLOCK, _FIELDS):
            price = add(_price, i + 3, base + 2)
            places = add(_places, i + 4, i + 5)
            status = add(_registration, price, places, pause)
            targets.append(add(_notice, i, i + 1, i + 2, status, footer))
    return tuple(nodes), tuple(targets)


def _edits(initial, rng):
    state = list(initial)
    frames = [{}]

    def post(edits):
        for key, value in edits.items():
            state[key] = value
        frames.append(edits)

    def booking(i):
        capacity, booked = state[i + 4:i + 6]
        cancel = booked == capacity or (booked > 0 and rng.randrange(5) == 0)
        return booked - 1 if cancel else booked + 1

    # Each centre has one editorial shift. Two centres pause bookings while
    # approving grants. Local changes still apply to the underlying records.
    offices = rng.sample(range(1, len(state), _BLOCK), len(_CENTRES))
    for shift, base in enumerate(offices):
        if shift == 2:
            post({0: "Late registration closes Friday at 17:00."})
        if shift == 6:
            post({0: None})
        records = range(base + 4, base + _BLOCK, _FIELDS)
        priced, roster, featured, moved = rng.sample(records, 4)
        post({priced + 5: booking(priced)})
        post({roster + 5: booking(roster), featured + 5: booking(featured)})
        post({featured: state[featured] + " — beginner session"})
        post({moved + 2: "Community Room"})
        post({base + 1: "Please check in at the welcome desk."})
        post({})
        review = shift in (1, 5)
        if review:
            post({base + 3: "grant review in progress"})
        post({base + 2: state[base + 2] + 250})
        post({priced + 3: state[priced + 3] + 100})
        post({roster + 5: booking(roster)})  # Reconcile an earlier reservation.
        if review:
            post({base + 3: None})
        day = state[featured + 1].split()[0]
        post({featured + 1: day + " 14:30–16:00"})
        post({moved + 2: state[moved + 2]})  # Confirm the room without changing it.
    return frames


def case(seed: int):
    rng = random.Random(seed)
    # Slot zero holds the city bulletin. Each centre has four shared inputs,
    # then a record of title, time, room, fee, capacity and bookings per class.
    data, names = [None], []
    for centre in _CENTRES:
        access = rng.choice(("Use the main entrance.", "Enter from the courtyard.",
                             "Follow signs to reception."))
        data.extend((centre, access, rng.choice((0, 250, 500)), None))
        for j, title in enumerate(rng.sample(_TITLES, _SESSIONS)):
            names.append(f"{centre}/class-{j + 1:02d}")
            time = _DAYS[j // 2] + (" 18:00–19:30" if j % 2 else " 10:00–11:30")
            room = rng.choice(("Studio A", "Studio B", "Gallery", "Hall"))
            fee = rng.choice((0, 500, 750, 995, 1200, 1500, 2250))
            capacity = rng.randint(8, 24)
            data.extend((title, time, room, fee, capacity, rng.randint(0, capacity)))
    initial = tuple(data)
    nodes, targets = _graph(initial)
    return initial, nodes, targets, tuple(names), _edits(initial, rng)


class _Board:
    """Render straight from the current inputs with a fixed, name-sorted layout."""

    def __init__(self, initial, names):
        self.data = list(initial)
        layout = []
        for i, name in enumerate(names):
            centre, local = divmod(i, _SESSIONS)
            layout.append((name, centre, 1 + centre * _BLOCK + 4 + local * _FIELDS))
        self.layout = sorted(layout)
        self.encode = json.JSONEncoder(ensure_ascii=True, separators=(",", ":"),
                                       allow_nan=False).encode

    def apply(self, edits) -> bytes:
        data = self.data
        for i, value in edits.items():
            data[i] = value

        suffix = "" if data[0] is None else "\n" + data[0]
        shared = []
        for base in range(1, len(data), _BLOCK):
            centre, access, grant, reason = data[base:base + 4]
            pause = None if reason is None else f"Bookings paused — {reason}"
            shared.append((grant, pause, f"{centre} · {access}{suffix}"))

        rows = []
        for name, section, i in self.layout:
            grant, status, footer = shared[section]
            title, time, room, fee, capacity, booked = data[i:i + _FIELDS]
            if status is None:
                cents = fee - grant
                price = "Free" if cents <= 0 else f"${cents // 100}.{cents % 100:02d}"
                left = capacity - booked
                if left > 1:
                    status = f"{price} · {left} seats left"
                elif left == 1:
                    status = f"{price} · 1 seat left"
                else:
                    status = f"{price} · Waitlist open"
            rows.append((name, f"{title}\n{time} · {room}\n{status}\n{footer}"))
        return (self.encode(rows) + "\n").encode("ascii")


def direct(initial, names):
    return _Board(initial, names)
