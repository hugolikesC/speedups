"""Deterministic batches for invoice calculations, dock planning and stock cards."""
from random import Random


def _charge(row):
    _, seats, days, excess, tax_bp = row
    if not days:
        return None
    # Monthly marginal prices in cents. Round each line half up.
    monthly = 1200 * seats - 250 * max(0, seats - 10) - 150 * max(0, seats - 50)
    subtotal = (monthly * days + 15) // 30 + 3 * excess
    tax = (subtotal * tax_bp + 5000) // 10000
    return subtotal, tax, subtotal + tax


def _terms(row):
    return row[1], row[2], row[3], row[4]


def _accounts(seed):
    draw = Random(f"accounts-{seed}").random
    rows = []
    for account in range(2400):
        tax_bp = (0, 500, 825, 2000)[int(4 * draw())]
        kind = draw()
        if kind < 0.55:
            seats = (1, 3, 5, 10, 20, 50, 100)[int(7 * draw())]
            days, excess = 30, 0
        elif kind < 0.95:
            seats = 1 + int(180 * draw())
            days = 1 + int(30 * draw())
            excess = int(4096 * draw())
        else:
            seats, days, excess = 1, 0, 0
        rows.append([account, seats, days, excess, tax_bp])
    return rows


def _first_slot(request):
    ready, deadline, minutes, openings = request
    for left, right in openings:
        if right <= ready:
            continue
        start = max(ready, left)
        finish = start + minutes
        if finish > deadline:
            break
        if finish <= right:
            return start
    return None


def _requests(seed):
    draw = Random(f"docks-{seed}").random

    def pick(n):
        return int(n * draw())

    calendars = []
    for _ in range(5):
        gaps = []
        left = 420 + pick(20)
        while left < 1020:
            right = min(1020, left + 20 + pick(36))
            gaps.append((left, right))
            left = right + 10 + pick(21)
        calendars.append(gaps)

    requests = []
    for i in range(48):
        ready = 420 + 10 * i + pick(10)
        requests.append((ready, ready + 30 + pick(91), 10 + pick(36), pick(5)))
    requests.extend(requests[pick(48)] for _ in range(16))
    requests.sort(key=lambda _: draw())
    return [(ready, deadline, minutes, tuple((a, b) for a, b in calendars[dock]))
            for ready, deadline, minutes, dock in requests]


def _stock_card(line):
    code, title, count, grams, labels, status = line.split(b"|")
    if status == b"X":
        return None
    sku = b"".join(code.upper().replace(b"-", b" ").split())
    name = b" ".join(title.lower().split())
    tags = tuple(sorted(tag.strip().lower() for tag in labels.split(b",")))
    units = int(count)
    return sku, name, units, units * int(grams), tags


def _catalogs(seed):
    draw = Random(f"catalogs-{seed}").random

    def product(number):
        prefix = ("hw", "FX", "mt")[int(3 * draw())]
        title = ("Hex  Bolt", "Flat washer", "Wing   Nut", "Lock WASHER")[int(4 * draw())]
        count = (10, 25, 50, 100)[int(4 * draw())]
        grams = 1 + int(35 * draw())
        labels = ("steel, Zinc", "BRASS, Indoor", "Outdoor, Stainless")[int(3 * draw())]
        status = "X" if draw() < 0.08 else "A"
        return f"{prefix}- {number:06d}| {title} |{count}|{grams}|{labels}|{status}"

    # Each branch exports a full catalog. Encode every occurrence separately.
    common = [product(i) for i in range(96)]
    lines = []
    for branch in range(16):
        local = [product(96 + branch * 32 + i) for i in range(32)]
        for text in sorted(common + local, key=lambda _: draw()):
            lines.append(text.encode("ascii"))
    return lines


def cases(seed):
    """Yield a pure operation, fresh input factory and optional key per batch."""
    yield "p-billing", _charge, lambda: _accounts(seed), _terms
    yield "p-dock-slot", _first_slot, lambda: _requests(seed), None
    yield "p-stock-card", _stock_card, lambda: _catalogs(seed), None
