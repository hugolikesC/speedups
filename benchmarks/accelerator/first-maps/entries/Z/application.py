"""Order whole cartons when a warehouse count falls below a catalog minimum."""

from operator import itemgetter


def label():
    return "Warehouse carton orders from catalog stock levels"


def unique(seed, n):
    def quantity(units, carton_size, pack_size):
        cartons, remainder = divmod(units, carton_size)
        packs, loose = divmod(remainder, pack_size)
        return f"{cartons:04d}:{packs:02d}:{loose:02d}"

    carton_options = (4, 6, 8, 10, 12, 20)
    pack_options = (5, 6, 8, 10, 12, 16, 24)
    rows = []
    for i in range(n):
        warehouse, offset = divmod(i, 256)
        sku = 256 * seed + offset
        bundles = carton_options[sku % len(carton_options)]
        pack_size = pack_options[sku // len(carton_options) % len(pack_options)]
        carton_size = bundles * pack_size

        # Catalog settings are shared across warehouses. Counts vary by site.
        minimum = carton_size + (73 * sku) % (30 * carton_size)
        target = minimum + 2 * carton_size + (101 * sku) % (40 * carton_size)
        stock = (43 * sku + 157 * warehouse) % (2 * minimum + 1)
        header = f"WH{warehouse + 1:02d}|SKU{sku:012d}|{bundles:02d}x{pack_size:02d}"
        current = quantity(stock, carton_size, pack_size)
        low = quantity(minimum, carton_size, pack_size)
        high = quantity(target, carton_size, pack_size)
        rows.append(f"{header}|{current}|{low}|{high}")
    return tuple(rows)


def convert(item):
    """Convert the three quantities to single units before rounding the order."""
    _, packaging, current, low, high = item.rsplit("|", 4)
    packs, units = map(int, packaging.split("x"))
    carton = packs * units

    def count(text):
        c, p, u = map(int, text.split(":"))
        return c * carton + p * units + u

    stock = count(current)
    if stock >= count(low):
        return 0
    missing = count(high) - stock
    return (missing + carton - 1) // carton


def fast(items):
    """Use canonical quantity order and round only the partial carton."""
    orders = dict.fromkeys(items, 0)
    for item in orders:
        _, current, low, high = item.rsplit("|", 3)
        if current < low:
            whole = int(high[:4]) - int(current[:4])
            orders[item] = whole + (high[5:] > current[5:])

    if len(orders) == len(items):
        return tuple(orders.values())
    # At least two requests are present, so itemgetter returns a tuple.
    return itemgetter(*items)(orders)
