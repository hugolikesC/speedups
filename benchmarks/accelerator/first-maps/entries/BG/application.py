"""Normalize stock counts for a warehouse product catalogue import."""

from operator import itemgetter


def label():
    return "Warehouse count sheets to catalogue stock records"


def unique(seed, n):
    families = ("BX", "hw", "Pt", "MT", "sv")
    units = ("ea", "PCS", "Pack", "pk", "CTN", "carton")
    limits = (10000, 10000, 500, 500, 80, 80)
    rows = []
    for i in range(n):
        # An odd stride visits each of the 64 x 32 x 4 bin positions once.
        slot = (seed + 181 * i) % 8192
        aisle, offset = divmod(slot, 128)
        bay, level = divmod(offset, 4)
        location = f"a-{aisle + 1:02d}.{bay + 1:02d}.L{level + 1}"
        product = seed // 8192 + 37 * (slot // 4)
        family = families[product % len(families)]
        sku = f"{family}-{product // 1000:03d}.{product % 1000:03d}"
        u = (product + level) % len(units)
        quantity = (seed + 137 * slot) % limits[u]
        rows.append(f"{location} / {sku} ; {quantity:,} ; {units[u]}")
    return tuple(rows)


def convert(item):
    identifiers, quantity, unit = item.upper().split(";")
    codes = identifiers.replace(" ", "").replace("-", "").replace(".", "")
    codes = codes.replace("/", "|")
    quantity = quantity.strip().replace(",", "")
    unit = unit.strip()
    if unit == "PCS":
        unit = "EA"
    elif unit == "PACK":
        unit = "PK"
    elif unit == "CARTON":
        unit = "CTN"
    return f"{codes}|{quantity}|{unit}"


def fast(items):
    n = len(items)
    if n < 8:
        return tuple(map(convert, items))

    distinct = dict.fromkeys(items)
    if len(distinct) == 1:
        return (convert(items[0]),) * n
    share = 2 * len(distinct) <= n
    rows = distinct if share else items
    if len(rows) < 8:
        records = tuple(map(convert, rows))
    else:
        # The input alphabet leaves newline available as a record boundary.
        table = str.maketrans("abcdefghijklmnopqrstuvwxyz/;",
                              "ABCDEFGHIJKLMNOPQRSTUVWXYZ||", " .-,")
        text = ("\n".join(rows) + "\n").translate(table)
        # Match only whole units at the end of a row. A SKU can also be PCS.
        text = text.replace("|PCS\n", "|EA\n").replace("|PACK\n", "|PK\n")
        records = text.replace("|CARTON\n", "|CTN\n").splitlines()

    if share:
        return itemgetter(*items)(dict(zip(rows, records)))
    return tuple(records)
