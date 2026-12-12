"""Four cold-input batches for ordered, pure transformations. Python 3.10+."""

import csv
import json
import random
import re
from unicodedata import normalize


def _factory(lines, *, binary=False):
    # Keep templates in the opposite representation. All payloads exceed one
    # character, so CPython produces a fresh object even for repeated values.
    if binary:
        text = tuple(lines)
        return lambda: [s.encode("utf-8") for s in text]
    data = tuple(s.encode("utf-8") for s in lines)
    return lambda: [b.decode("utf-8") for b in data]


def _read_mapping():
    # Read only the shipped mapping, never the host's MIME configuration.
    try:
        from pathlib import Path
        from sysconfig import get_path

        with (Path(get_path("stdlib")) / "mimetypes.py").open("rb") as source:
            return source.read(262144)
    except (ImportError, KeyError, OSError, TypeError):
        return b""


def _media_pool(data):
    labels = re.findall(
        rb"""(?m)^[ \t]*['"]\.[-+\w.]+['"][ \t]*:[ \t]*['"]([-+\w.]+/[-+\w.]+)['"]""",
        data,
    )
    if 16 <= len(labels) <= 8192:
        return "mimetypes.py", [s.decode("ascii") for s in labels]
    return "synthetic", [
        f"{family}/x-sample-{i % 48}{suffix}"
        for i in range(64)
        for family, suffix in (("image", ""), ("text", ""), ("application", "+json"))
    ]


def _media(label):
    family, subtype = label.lower().split("/", 1)
    stem, plus, suffix = subtype.rpartition("+")
    return (family, stem, suffix) if plus else (family, subtype, "")


def _carton(record):
    stock, length, width, height = next(csv.reader([record], strict=True))
    a, b, c = int(length), int(width), int(height)
    return stock, a * b * c, 2 * (a * b + b * c + c * a)


def _label(record):
    return record.partition("\t")[2]


def _department(record):
    path = normalize("NFKC", _label(record)).casefold()
    return tuple(" ".join(part.split()) for part in path.split("/"))


def _order(payload):
    doc = json.loads(payload)
    lines = doc["lines"]
    units = sum(q for q, price in lines)
    cents = sum(q * price for q, price in lines)
    return doc["order"], units, cents


def cases(seed):
    """Return (name, function, fresh list factory, optional sufficient key) tuples."""
    rng = random.Random(seed)
    cartons = [
        f'"{stock}",{a},{b},{c}'
        for stock in ("Kraft, plain", "Kraft, reinforced", "Card, white", "Board, recycled")
        for a, b in ((160, 110), (210, 150), (260, 185), (310, 220), (420, 300), (510, 340))
        for c in (40, 80, 125, 180)
    ]
    boxes = _factory(rng.choice(cartons) for _ in range(1536))

    paths = [
        f"{group} / {item}"
        for group, items in (
            ("Café supplies", ("Paper filters", "Espresso cups", "Milk jugs", "Coffee beans")),
            ("Home office", ("Task chairs", "Desk lamps", "Cable ties", "Paper trays")),
            ("Art supplies", ("Crayons", "Paint brushes", "Canvas rolls", "Water colours")),
            ("Audio", ("Studio mixers", "Speakers", "Headphones", "Audio cables")),
        )
        for item in items
    ]
    spellings = [
        variant
        for path in paths
        for variant in (
            path,
            normalize("NFD", path.upper().replace("/", "／")),
            "  " + path.lower().replace(" ", "  ") + "  ",
        )
    ]
    products = _factory(f"P{i:06d}\t{rng.choice(spellings)}" for i in range(1280))

    orders = []
    for number in range(512):
        lines = [[rng.randint(1, 8), rng.randint(50, 9999)] for _ in range(rng.randint(2, 5))]
        orders.append(json.dumps({"order": number, "lines": lines}, separators=(",", ":")))

    # Draw last so the local Python distribution cannot change the other inputs.
    _, media = _media_pool(_read_mapping())
    rng.shuffle(media)
    return [
        ("g-media", _media, _factory(media), None),
        ("g-cartons", _carton, boxes, None),
        ("g-departments", _department, products, _label),
        ("g-orders", _order, _factory(orders, binary=True), None),
    ]
