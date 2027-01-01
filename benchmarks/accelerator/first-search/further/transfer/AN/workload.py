"""Reconcile bulk packaging quantities across two invoice layouts.

A buyer searches for the quantity and unit on a shipment record, both with
and without thousands separators. Each invoice uses one convention. Giving
each line a distinct seven-digit whole quantity keeps the alternate spelling
absent even when many invoices list the same supply. Rates are per thousand
units in US cents. Line amounts round to the nearest cent, with ties up.
"""

from random import Random


# Material, unit, decimal places on a shipment record, usual rate.
SUPPLIES = (
    ("Paper labels", "pcs", 0, 380),
    ("Carton seals", "pcs", 0, 790),
    ("Corner tabs", "pcs", 0, 580),
    ("Binding cord", "m", 1, 1450),
    ("Packing film", "m", 2, 2560),
    ("Ribbon", "m", 2, 1950),
    ("Adhesive", "g", 3, 870),
    ("Printing ink", "g", 3, 2850),
)
LINE = "{:>4}  {:<16}  {:>18}  {:>10}  {:>14}\n"


def _money(cents):
    return f"{cents // 100:,}.{cents % 100:02d}"


def generate(seed, count, length, terms):
    rng = Random(seed)
    heading = LINE.format("Line", "Material", "Quantity", "USD/1000", "Amount USD")
    rows = (length - len(heading) - 80) // len(heading)
    amounts = iter(rng.sample(range(1_000_000, 10_000_000), count * rows))
    invoice = rng.randrange(100000, 900000)
    files = []
    quantities = []
    for page in range(count):
        grouped = rng.randrange(2)
        lines = [f"BULK SUPPLY INVOICE {invoice + page}\n", heading]
        due = 0
        for line in range(1, rows + 1):
            material, unit, digits, rate = rng.choice(SUPPLIES)
            whole = next(amounts)
            scale = 10 ** digits
            fraction = rng.randrange(scale)
            tail = f".{fraction:0{digits}d}" if digits else ""
            plain = f"{whole}{tail} {unit}"
            separated = f"{whole:,}{tail} {unit}"
            quantities.append((plain, separated))
            label = separated if grouped else plain

            price = rate + rng.randint(-25, 25)
            divisor = 1000 * scale
            cents = ((whole * scale + fraction) * price + divisor // 2) // divisor
            due += cents
            lines.append(LINE.format(line, material, label, _money(price), _money(cents)))

        lines.append(f"Total due USD {_money(due)}\n")
        page_bytes = "".join(lines).encode("ascii")
        files.append(page_bytes.ljust(length - 1) + b"\n")

    words = []
    for pair in rng.sample(quantities, (terms + 1) // 2):
        words.extend(label.encode("ascii") for label in pair)
    rng.shuffle(words)
    return tuple(files), tuple(words[:terms])
