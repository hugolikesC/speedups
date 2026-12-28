"""Pallet spaces for single-product warehouse stock counts."""


def label():
    return "Warehouse pallet spaces from product packing rules"


def unique(seed, n):
    """Permute 128 packing formats with 64 different counts per format."""
    packs = (1, 4, 6, 8, 10, 12, 16, 24)
    widths = (4, 6, 8, 10)
    stride = 1949 + 2 * (seed // 8192)
    records = []
    for i in range(n):
        style, lot = divmod((seed + stride * i) % 8192, 64)
        units = packs[style // 16]
        width = widths[(style // 4) % 4]
        height = 3 + style % 4
        code = (units - 1) * 10000 + (width - 1) * 100 + height - 1
        quantity = (seed + 137 * lot + 97 * style) % 10000
        records.append(quantity * 1000000 + code)
    return tuple(records)


def convert(item):
    """Round up incomplete cartons, layers and pallets in that order."""
    quantity, code = divmod(item, 1000000)
    pack, rest = divmod(code, 10000)
    width, height = divmod(rest, 100)
    cartons = (quantity + pack) // (pack + 1)
    layers = (cartons + width) // (width + 1)
    return (layers + height) // (height + 1)


def fast(items):
    """Share packing capacities within the batch and round only once."""
    n = len(items)
    if n < 2:
        return tuple(map(convert, items))
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (convert(items[0]),) * n

    # Use an extra index only when the prefix already has substantial repeats.
    index = None
    if n >= 32 and len(set(items[:32])) <= 24:
        index = dict.fromkeys(items)

    capacities = {}
    result = []
    records = items if index is None else index
    for item in records:
        quantity, code = divmod(item, 1000000)
        capacity = capacities.get(code)
        if capacity is None:
            pack, rest = divmod(code, 10000)
            width, height = divmod(rest, 100)
            capacity = (pack + 1) * (width + 1) * (height + 1)
            capacities[code] = capacity
        spaces = 1 + (quantity - 1) // capacity
        if index is None:
            result.append(spaces)
        else:
            index[item] = spaces
    if index is None:
        return tuple(result)
    return tuple(map(index.__getitem__, items))
