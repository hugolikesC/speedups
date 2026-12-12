"""Two inventory graphs for an online stream of edits to the input records."""
from functools import partial


class _Graph:
    def __init__(self, initial):
        self.initial = tuple(initial)
        self.nodes = []
        self.targets = []

    def add(self, fn, *parents):
        index = len(self.initial) + len(self.nodes)
        self.nodes.append((fn, parents))
        return index

    def finish(self, frames):
        return self.initial, tuple(self.nodes), tuple(self.targets), frames


def _draws(seed):
    # Private Park–Miller generator. Only integer operations affect the sequence.
    state = seed % 2_147_483_646 + 1

    def below(limit):
        nonlocal state
        state = state * 48_271 % 2_147_483_647
        return state * limit // 2_147_483_647

    return below


def _margin(stock, reserved, held, floor):
    return stock - reserved - held - floor


def _promise(margin):
    return max(0, margin)


def _shortfall(margin):
    return max(0, -margin)


def _total(*parts):
    return sum(parts)


def _rollup(graph, branches):
    split, single, need = zip(*branches)
    result = (graph.add(_total, *split), graph.add(max, *single), graph.add(_total, *need))
    graph.targets.extend(result)
    return result


def _warehouses(draw):
    # One safety floor per SKU, then one stock record per (SKU, depot).
    initial = [2 + draw(7) for _ in range(12)]
    for _ in range(12 * 12):
        stock = 6 + draw(55)
        initial.extend((stock, draw(stock + 6), draw(4)))
    graph = _Graph(initial)
    for sku in range(12):
        regions = []
        for region in range(3):
            sites = []
            for site in range(4):
                base = 12 + 3 * (12 * sku + 4 * region + site)
                margin = graph.add(_margin, base, base + 1, base + 2, sku)
                free = graph.add(_promise, margin)
                sites.append((free, free, graph.add(_shortfall, margin)))
            regions.append(_rollup(graph, sites))
        _rollup(graph, regions)

    state = initial.copy()
    frames = [{}]
    for tick in range(1, 112):
        sku = draw(12)
        base = 12 + 3 * (12 * sku + draw(12))
        stock, reserved, held = state[base:base + 3]
        event, amount = draw(10), 1 + draw(5)
        if tick % 16 == 15:
            edits = {}  # End-of-day poll.
        elif tick % 16 == 0:
            edits = {sku: 2 + draw(7)}  # Review one product's safety floor.
        elif event < 4:
            edits = {base + 1: reserved + amount}
        elif event == 4:
            edits = {base + 1: max(0, reserved - amount)}
        elif event < 7:
            # Dispatching reserved units leaves the unreserved balance intact.
            shipped = min(amount, stock - held, reserved)
            edits = {base: stock - shipped, base + 1: reserved - shipped}
        elif event == 7:
            edits = {base: stock + 12}
        elif event == 8:
            edits = {base + 2: min(stock, draw(6))}
        else:
            edits = {base: stock}  # Cycle count confirmed.
        for i, value in edits.items():
            state[i] = value
        frames.append(edits)
    return graph.finish(frames)


SIZES = (4, 6, 8, 10, 12)
COMMON = ("label", "bag", "table-mat", "wipe")
# Each recipe gives the project-specific quantities for one participant.
PROJECTS = (
    ("mosaic", (("tile", 12), ("board", 1), ("paste", 1), ("grout", 1))),
    ("weaving", (("loom", 1), ("yarn", 4), ("shuttle", 1), ("warp", 1))),
    ("printing", (("stamp", 1), ("ink-pad", 1), ("print-card", 6), ("roller", 1))),
    ("binding", (("cover", 2), ("page", 12), ("thread", 1), ("spine-strip", 1))),
    ("collage", (("paper", 4), ("mount", 1), ("glue-stick", 1), ("shape", 8))),
    ("origami", (("square", 6), ("guide", 1), ("envelope", 1), ("tag", 2))),
    ("beading", (("bead", 20), ("cord", 1), ("clasp", 1), ("spacer", 2))),
    ("pottery", (("clay", 2), ("sponge", 1), ("tool", 2), ("tray", 1))),
)


def _common(students, cartons):
    # The same bin supplies the individual labels and the carton labels.
    return students + cartons, students, students // 2, 2 * students


def _supplies(sizes):
    return tuple(n * amount for n, (_, parts) in zip(sizes, PROJECTS) for _, amount in parts)


def _available(stock, committed, buffer):
    return max(0, stock - committed - buffer)


def _capacity(units, available):
    return available // units


def _limiter(parts, count, *limits):
    return parts[limits.index(count)]


def _badge(count):
    return "sold out" if count == 0 else "low" if count < 3 else "ready"


def _workshops(draw):
    def bookings():
        sizes = tuple(SIZES[draw(len(SIZES))] for _ in PROJECTS)
        return _common(sum(sizes), len(sizes)) + _supplies(sizes)

    # One booking per project each day. Specialist supplies come in larger
    # lots and carry an extra half day of stock compared to common supplies.
    full = (max(SIZES),) * len(PROJECTS)
    peak = _common(sum(full), len(full)) + _supplies(full)
    reorder = [v if i < 4 else v + v // 2 for i, v in enumerate(peak)]
    lots = [(v if i < 4 else 2 * v) + draw(v) for i, v in enumerate(peak)]
    stock = [v + draw(lot) for v, lot in zip(reorder, lots)]
    committed = bookings()
    graph = _Graph(x for i, v in enumerate(peak) for x in (stock[i], committed[i], v // 4))
    free = [graph.add(_available, i, i + 1, i + 2) for i in range(0, len(graph.initial), 3)]
    for size in SIZES:
        demand = _common(size, 1) + _supplies((size,) * len(PROJECTS))
        fits = [graph.add(partial(_capacity, n), amount) for n, amount in zip(demand, free)]
        for project, (_, parts) in enumerate(PROJECTS):
            start = 4 + 4 * project
            limits = fits[:4] + fits[start:start + 4]
            labels = COMMON + tuple(name for name, _ in parts)
            count = graph.add(min, *limits)
            first = graph.add(partial(_limiter, labels), count, *limits)
            graph.targets.extend((count, first, graph.add(_badge, count)))

    frames = [{}]
    for _ in range(79):
        next_day = bookings()
        edits = {}
        for i, booked in enumerate(committed):
            stock[i] -= booked
            if stock[i] < reorder[i]:
                stock[i] += lots[i]
            edits[3 * i] = stock[i]
            edits[3 * i + 1] = next_day[i]
        committed = next_day
        frames.append(edits)
    return graph.finish(frames)


def cases(seed: int) -> dict[str, tuple]:
    """Build a sparse depot ledger and a broad workshop inventory refresh."""
    draw = _draws(seed)
    return {"depot-balances": _warehouses(draw), "workshop-bundles": _workshops(draw)}
