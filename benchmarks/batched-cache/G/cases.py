"""Synthetic retail requests for a fixed price book and inventory snapshot."""

from html import escape
import json
from random import Random
from types import MappingProxyType


def _checkout(rng):
    # Base prices are cents per 100 g. Each family has a popular variant.
    families = (
        ("Rolled oats", 45), ("Brown rice", 38), ("Red lentils", 65),
        ("Dried apricots", 180), ("Cocoa powder", 220), ("Baking flour", 29),
        ("Raw sugar", 34), ("Pumpkin seeds", 150), ("Couscous", 52),
        ("Chickpeas", 56), ("Ground coffee", 260), ("Corn flakes", 88),
    )
    offers = {}
    staples, other = [], []
    for food, base in families:
        variants = []
        for brand in ("Bay & Field", "Market Kitchen", "Grove", "Hearth"):
            for grams in (250, 400, 750):
                number = len(offers) + 1
                price = base * grams // 100 + rng.randint(-10, 20)
                discount = rng.choice((0, 0, 0, 10, 15, 20))
                offers[f"G{number:04d}"] = (f"{brand} {food}", grams, price, discount)
                variants.append(number)
        staples.append(variants.pop(rng.randrange(len(variants))))
        other.extend(variants)

    baskets = []
    for _ in range(60):
        picks = rng.sample(staples, rng.randint(4, 8))
        picks.extend(rng.sample(other, rng.randint(3, 10)))
        rng.shuffle(picks)
        scans = []
        for number in picks:
            units = 2 if rng.randrange(5) == 0 else 1
            scans.extend(f"G{number:04d}" for _ in range(units))
        baskets.append(scans)
    return MappingProxyType(offers), baskets


def _inventory(rng):
    # Each matched code has one JSON document in the inventory snapshot.
    numbers = list(range(1, 901))
    missing = set(rng.sample(numbers, 18))
    documents = {}
    for number in numbers:
        if number in missing:
            continue
        minimum = rng.randint(8, 32)
        document = {
            "bins": [rng.randint(0, 18) for _ in range(rng.randint(1, 4))],
            "allocated": rng.randint(0, 12),
            "inbound": rng.choice((0, 0, 0, 6, 12)),
            "minimum": minimum,
            "target": minimum + rng.randint(10, 40),
            "pack": rng.choice((4, 6, 8, 12, 24)),
        }
        documents[f"W{number:05d}"] = json.dumps(document, separators=(",", ":"))

    # One review page per group of 30. An independent spot check follows.
    rng.shuffle(numbers)
    batches = []
    for view in (numbers, rng.sample(numbers, 45)):
        for i in range(0, len(view), 30):
            batches.append([f"W{number:05d}" for number in view[i:i + 30]])
    return MappingProxyType(documents), batches


def _inputs(seed):
    root = Random(seed)
    checkout_seed, stock_seed = root.getrandbits(64), root.getrandbits(64)
    return _checkout(Random(checkout_seed)), _inventory(Random(stock_seed))


def _money(cents):
    return "$" + f"{cents // 100}.{cents % 100:02d}"


def _receipt_renderer(offers):
    def receipt(sku):
        offer = offers.get(sku)
        if offer is None:
            return None
        title, grams, price, discount = offer
        # Round the sale price first, then its cost per 100 g, half cents up.
        paid = (price * (100 - discount) + 50) // 100
        unit = (paid * 100 + grams // 2) // grams
        return (f"<tr><td>{escape(title, quote=False)} ({grams} g)</td>"
                f"<td>{_money(paid)}</td><td>{_money(unit)} / 100 g</td></tr>")

    return receipt


def _replenishment(documents):
    def restock(sku):
        raw = documents.get(sku)
        if raw is None:
            return None
        item = json.loads(raw)
        available = sum(item["bins"]) + item["inbound"] - item["allocated"]
        if available >= item["minimum"]:
            return 0
        gap = item["target"] - available
        return (gap + item["pack"] - 1) // item["pack"]

    return restock


def cases(seed):
    """Return two (name, evaluator, list of request lists) triples in order."""
    (offers, baskets), (documents, pages) = _inputs(seed)

    return [
        ("g-receipts", _receipt_renderer(offers), baskets),
        ("g-restock", _replenishment(documents), pages),
    ]
