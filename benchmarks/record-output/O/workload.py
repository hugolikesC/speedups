"""Generated stationery inventory snapshots. All monetary amounts are cents."""

from random import Random


# Description, units per selling pack, unit name, packs per carton, base price.
_PRODUCTS = (
    ("A4 copy paper, 80 g/m²", 500, "sheets", 5, 895),
    ("Fine black pens", 12, "pens", 8, 1295),
    ("Hardcover notebook", 192, "pages", 16, 1490),
    ("Filing tabs, assorted colours", 48, "tabs", 12, 650),
    ("Whiteboard markers", 4, "markers", 24, 795),
    ("Postal envelopes, DL", 50, "envelopes", 10, 595),
    ('Clear pockets, 9" × 12"', 25, "pockets", 12, 720),
    ("A5 ruled pads", 3, "pads", 12, 845),
    ("Document wallets", 5, "wallets", 16, 550),
    ("Étiquettes 63 × 38 mm", 210, "labels", 20, 1260),
    ("2B pencils", 12, "pencils", 20, 495),
    ("Drawing paper", 40, "sheets", 12, 685),
    ("Binder clips", 24, "clips", 16, 425),
    ("Index cards", 100, "cards", 24, 575),
    ("Erasers", 3, "erasers", 24, 310),
    ("Blue gel refills", 6, "refills", 12, 840),
    ("Grid exercise books", 5, "books", 10, 795),
    ("Sticky notes", 6, "pads", 16, 680),
    ("Desk organiser", 1, "tray", 8, 1595),
    ("Brown kraft wrap", 10, "metres", 12, 920),
)
_SHOPS = ("Central", "North Arcade", "East End", "Quayside",
          "Marché", "Kiosk \"B\"", "西口店", "Arts & Crafts")


def _code(item):
    return f"ST{101 + item}"


def _label(version):
    item, sale = divmod(version, 2)
    name, count, unit, carton, price = _PRODUCTS[item]
    return {
        "sku": _code(item),
        "name": name,
        "pack": {"quantity": count, "unit": unit, "per_carton": carton},
        "price": {"currency": "AUD", "cents": price * 85 // 100 if sale else price},
        "special": bool(sale),
    }


def _assortments(seed):
    rng = Random(seed)
    options = range(6, len(_PRODUCTS))
    stock = [list(range(6)) + rng.sample(options, 9) for _ in _SHOPS]
    snapshots = []
    for day in range(21):
        # Rotate one optional line at one shop every fourth day.
        if day % 4 == 2:
            shop = rng.choice(stock)
            fresh = rng.choice([i for i in options if i not in shop])
            shop[rng.randrange(6, len(shop))] = fresh

        rows = []
        for branch, shop in enumerate(_SHOPS):
            start = 10 + branch // 2
            for item in stock[branch]:
                sale = ((item == 0 and 4 <= day < 9) or
                        (item == 1 and start <= day < start + 4))
                rows.append((shop + "/" + _code(item), 2 * item + int(sale)))
        rng.shuffle(rows)
        table = dict(rows)
        values = {v: _label(v) for v in dict.fromkeys(table.values())}
        snapshots.append((table, values))
    return snapshots


def _move(bins, source, dest, amount):
    bins[source][0] -= amount
    bins[dest][0] += amount


def _post(rng, inventory, tick):
    for item, bins in enumerate(inventory):
        # A transfer of six packs is reversed in the following scanner export.
        if item == 0 and tick in (1, 2):
            _move(bins, tick - 1, 2 - tick, 6)
            continue
        if rng.randrange(6) == 0:
            continue
        source, dest, other = rng.sample(range(4), 3)
        total, held = bins[source]
        _move(bins, source, dest, min(total - held, rng.randint(1, 9)))
        if rng.randrange(5):
            total, held = bins[other]
            packs = rng.randint(1, 8)
            if held and rng.randrange(2):
                bins[other][1] -= min(packs, held)
            else:
                bins[other][1] += min(packs, total - held)


def _balances(seed):
    rng = Random(seed)
    inventory = [[[rng.randint(60, 150), rng.randint(5, 35)] for _ in range(4)]
                 for _ in _PRODUCTS]
    revisions = {}
    snapshots = []
    for tick in range(24):
        if tick:
            _post(rng, inventory, tick)
        rows, values = [], {}
        for item, bins in enumerate(inventory):
            for slot, (total, held) in enumerate(bins):
                name = f"{_code(item)}/B{slot + 1}"
                # A return to an earlier balance restores its row revision.
                state = (name, total, held)
                version = revisions.setdefault(state, 10000 + len(revisions))
                rows.append((name, version))
                values[version] = {"on_hand": total, "reserved": held, "available": total - held}
        rng.shuffle(rows)
        snapshots.append((dict(rows), values))
    return snapshots


def cases(seed: int) -> dict[str, list[tuple[dict[str, int], dict[int, object]]]]:
    return {"o-shop-assortments": _assortments(seed), "o-bin-balances": _balances(seed)}
