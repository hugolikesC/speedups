"""A yarn retailer's colour-level replenishment plan and supplier order totals."""

import json
from random import Random


_LINES = ("Merino DK", "Canvas cotton", "Été linen", "Soft alpaca",
          "Sock 4 ply", "Bamboo & silk", 'Roving "Cloud"', "Tweed aran")
_SHADES = ("Slate", "Amber", "Navy", "Rose", "Moss", "Écru",
           "Olive", "Cloud", "Café", "Plum", "Lagoon", "Honey")


def _blocks(size):
    # Each line has carton size, unit cost and order minimum, then four
    # slots per shade for on hand, inbound, forecast and closing buffer.
    width = 3 + 4 * len(_SHADES)
    return tuple((base, range(base + 3, base + width, 4)) for base in range(0, size, width))


def _inventory(rng):
    raw = []
    for line in range(len(_LINES)):
        pack = rng.choice((5, 10))
        raw.extend((pack, 5 * rng.randint(68, 150), 2500 * rng.randint(6, 12)))
        for shade in range(len(_SHADES)):
            demand = rng.randint(10, 36)
            buffer = rng.randint(3, 10)
            inbound = pack if shade == 0 else pack * rng.choice((0, 0, 1, 2))
            # A recently restocked line, a depleted one and a mixed assortment.
            margin = rng.randint(9, 18) if line == 0 else rng.randint(-9, 14)
            if line == 1:
                margin -= 6
            hand = max(0, demand + buffer + margin - inbound)
            raw.extend((hand, inbound, demand, buffer))
    return tuple(raw)


def _events(rng, initial):
    stock = list(initial)
    blocks = _blocks(len(stock))
    frames = [{}]
    for tick in range(1, 112):
        base, shades = rng.choice(blocks)
        pos = rng.choice(shades)
        if tick % 31 == 0:
            edits = {}
        elif tick % 23 == 0:
            edits = {pos: stock[pos]}  # Recount confirms the same quantity.
        elif tick == 53:
            edits = {base + 1: stock[base + 1] + 15}  # Revised supplier quote.
        elif tick % 11 == 0:
            # Receive one carton from an already confirmed consignment.
            pending = [(s, stock[b]) for b, group in blocks for s in group if stock[s + 1]]
            pos, pack = rng.choice(pending)
            edits = {pos: stock[pos] + pack, pos + 1: stock[pos + 1] - pack}
        elif tick % 7 == 0:
            # The buyer independently confirms an additional incoming carton.
            edits = {pos + 1: stock[pos + 1] + stock[base]}
        elif tick % 5 == 0:
            edits = {pos + 2: max(0, stock[pos + 2] + rng.choice((-4, -2, 2, 4)))}
        else:
            # One customer basket can include several colours of the same yarn.
            basket = rng.sample(shades, rng.choice((1, 1, 2, 3)))
            edits = {s: max(0, stock[s] - rng.randint(1, 5)) for s in basket}
        for i, value in edits.items():
            stock[i] = value
        frames.append(edits)
    return frames


def _closing(hand, inbound, demand):
    return hand + inbound - demand


def _shortfall(closing, buffer):
    return max(0, buffer - closing)


def _cartons(shortfall, pack):
    return (shortfall + pack - 1) // pack


def _deficit(closing):
    return int(closing < 0)


def _multiply(a, b):
    return a * b


def _total(*terms):
    return sum(terms)


def _gap(spend, minimum):
    return max(0, minimum - spend) if spend else 0


def _status(spend, gap):
    if not spend:
        return None
    return "hold" if gap else "ready"


def _eligible(spend, gap):
    return 0 if gap else spend


def case(seed: int):
    rng = Random(seed)
    initial = _inventory(rng)
    nodes, targets, names = [], [], []

    def node(fn, *parents):
        nodes.append((fn, parents))
        return len(initial) + len(nodes) - 1

    def show(name, index):
        names.append(name)
        targets.append(index)

    costs, eligible = [], []
    for line, (base, shades) in zip(_LINES, _blocks(len(initial))):
        carton_cost = node(_multiply, base, base + 1)
        cartons, deficits = [], []
        for shade, pos in zip(_SHADES, shades):
            closing = node(_closing, pos, pos + 1, pos + 2)
            shortfall = node(_shortfall, closing, pos + 3)
            quantity = node(_cartons, shortfall, base)
            cartons.append(quantity)
            deficits.append(node(_deficit, closing))
            show(f"{line} / {shade} / cartons", quantity)
        count = node(_total, *cartons)
        spend = node(_multiply, count, carton_cost)
        gap = node(_gap, spend, base + 2)
        show(line + " / cartons", count)
        show(line + " / subtotal cents", spend)
        show(line + " / deficit shades", node(_total, *deficits))
        show(line + " / minimum gap cents", gap)
        show(line + " / status", node(_status, spend, gap))
        costs.append(spend)
        eligible.append(node(_eligible, spend, gap))
    show("all lines / proposed cents", node(_total, *costs))
    show("all lines / ready cents", node(_total, *eligible))
    return initial, tuple(nodes), tuple(targets), tuple(names), _events(rng, initial)


class _Direct:
    def __init__(self, initial, names):
        self.stock = list(initial)
        self.blocks = _blocks(len(initial))
        self.order = sorted((name, i) for i, name in enumerate(names))
        self.encode = json.JSONEncoder(ensure_ascii=True, separators=(",", ":"),
                                       allow_nan=False).encode

    def apply(self, edits):
        stock = self.stock
        for i, replacement in edits.items():
            stock[i] = replacement
        values = []
        proposed = ready = 0
        for base, shades in self.blocks:
            pack, cost, minimum = stock[base], stock[base + 1], stock[base + 2]
            count = deficits = 0
            for s in shades:
                closing = stock[s] + stock[s + 1] - stock[s + 2]
                need = stock[s + 3] - closing
                quantity = (need + pack - 1) // pack if need > 0 else 0
                values.append(quantity)
                count += quantity
                if closing < 0:
                    deficits += 1
            spend = count * pack * cost
            gap = minimum - spend if 0 < spend < minimum else 0
            status = "hold" if gap else ("ready" if spend else None)
            values.extend((count, spend, deficits, gap, status))
            proposed += spend
            if not gap:
                ready += spend
        values.extend((proposed, ready))
        rows = [(name, values[i]) for name, i in self.order]
        return (self.encode(rows) + "\n").encode("ascii")


def direct(initial, names):
    return _Direct(initial, names)
