"""Workshop dispatch cards from a request ledger and live booking boards."""

from collections import Counter
from random import Random


def label():
    return "Workshop material demand and tool availability"


def _route(request, read):
    material, tool, blocks = request
    location = read(material)
    if location is None:
        return None
    return location, tool, blocks, read(tool)


def _card(route):
    if route is None:
        return "Restock"
    location, tool, blocks, calendar = route
    first = calendar.find(b"." * blocks)
    if first < 0:
        return f"Hold in {location} until {tool} opens"
    hour, minute = divmod(9 * 60 + first * 30, 60)
    return f"Pick from {location} for {tool} at {hour:02d}:{minute:02d}"


def direct(payload):
    (catalog, initial, k), frames = payload
    records = {row[0].encode("ascii"): row for row in catalog}
    fields = dict(initial)
    read = fields.__getitem__
    replies = []
    for ledger, updates in frames:
        fields.update(updates)
        # Each ticket contains a numeric ID followed by one material code.
        counts = Counter(ledger.split()[1::2])
        leaders = sorted(records, key=counts.__getitem__, reverse=True)[:k]
        requests = map(records.__getitem__, leaders)
        replies.append(tuple((row[0], _card(_route(row, read))) for row in requests))
    return tuple(replies)


def integrated(engine, payload):
    (catalog, initial, k), frames = payload
    vocabulary = tuple(row[0].encode("ascii") for row in catalog)
    demand = engine.words(vocabulary, k)
    dispatch = engine.watch(_route, dict(initial)).then(_card)
    replies = []
    for ledger, updates in frames:
        requests = tuple(catalog[i] for i in demand.apply(ledger))
        cards = dispatch.apply(requests, dict(updates))
        replies.append(tuple((row[0], card) for row, card in zip(requests, cards)))
    return tuple(replies)


# Each rack groups materials that use the same tool and booking duration.
_RACKS = (
    ("panel saw", 2, ("birch_ply", "poplar_ply", "pine_board", "oak_board", "hardboard")),
    ("paper trimmer", 1, ("card_stock", "linen_paper", "kraft_paper", "vellum", "mat_board")),
    ("vinyl cutter", 1, ("gold_film", "clear_film", "blue_vinyl", "stencil_film", "flock")),
    ("sewing machine", 2, ("denim", "cotton", "linen", "canvas", "twill")),
    ("sheet shear", 1, ("copper_sheet", "brass_sheet", "aluminium", "tin_plate", "zinc")),
    ("scroll saw", 2, ("basswood", "balsa", "cedar", "walnut", "maple")),
)


def _calendar(rng):
    return bytes(rng.choices(b"...XX", k=16))


def _frames(rng, setup, turnover):
    catalog, initial, k = setup
    codes = [row[0] for row in catalog]
    tools = [tool for tool, _, _ in _RACKS]
    locations = [None] + [f"B{i}" for i in range(1, len(tools) + 1)]
    state = dict(initial)
    frames = []
    for shift in range(16):
        if not shift or turnover:
            # Confirmed opening requests stay on the board. Later ones can change.
            tickets = rng.sample(codes, k) + rng.choices(codes, k=200)
        elif shift % 4:
            start = rng.randrange(k, len(tickets) - 1)
            tickets[start:start + 2] = rng.choices(codes, k=2)
        ledger = "".join(f"{i:04d}\t{code}\n" for i, code in enumerate(tickets, 1))
        if not shift:
            updates = ()
        elif turnover:
            updates = tuple((tool, _calendar(rng)) for tool in tools)
            updates += tuple((code, rng.choice(locations)) for code in rng.sample(codes, 10))
        elif shift % 3 == 0:
            updates = ((rng.choice(codes), rng.choice(locations)),)
        else:
            tool = rng.choice(tools)
            slots = bytearray(state[tool])
            i = rng.randrange(len(slots))
            slots[i] = ord("X") if slots[i] == ord(".") else ord(".")
            updates = ((tool, bytes(slots)),)
        state.update(updates)
        frames.append((ledger.encode("ascii"), updates))
    return tuple(frames)


def inputs(seed):
    rng = Random(seed)
    catalog = tuple((code, tool, blocks)
                    for tool, blocks, codes in _RACKS for code in codes)
    bins = tuple((code, f"B{i}") for i, (_, _, codes) in enumerate(_RACKS, 1)
                 for code in codes)
    calendars = tuple((tool, _calendar(rng)) for tool, _, _ in _RACKS)
    setup = (catalog, bins + calendars, 8)
    return {"local": (setup, _frames(rng, setup, False)),
            "turnover": (setup, _frames(rng, setup, True))}
