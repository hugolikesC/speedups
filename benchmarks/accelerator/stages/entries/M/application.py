"""Print product names for individually numbered rolls of adhesive labels."""


def label():
    return "Label roll tickets to shelf names and liner lengths"


def make(seed, n, k):
    """Give each roll a serial and cycle through k distinct specifications."""
    if not n:
        return ()
    base = (seed - 1) * 24_781
    serial = (seed - 1) >> 17
    tickets = []
    for i in range(n):
        variant = (base + 47_713 * (i % k)) % 131_072
        stock = 1 + (variant & 3)
        width = 20 + 2 * ((variant >> 2) & 63)
        height = 10 + 3 * ((variant >> 8) & 31)
        count = 125 * (1 + (variant >> 13))
        product = ((stock * 1000 + width) * 1000 + height) * 10_000 + count
        tickets.append(product * 10_000 + (serial + i) % 10_000)
    return tuple(tickets)


def prepare(item):
    """Remove the individual roll serial to get the catalog product code."""
    return str(item // 10_000)


def _material(stock):
    return ("Matte", "Gloss", "Kraft", "Clear")[stock - 1]


def _details(height, count):
    # The liner includes a 2 mm gap for every label, including the last.
    metres, mm = divmod(count * (height + 2), 1000)
    unit = "label" if count == 1 else "labels"
    return f"{height} mm - {count:,} {unit} - {metres}.{mm:03d} m"


def finish(value):
    """Parse stock, width, height and quantity from an eleven-digit code."""
    name = _material(int(value[0]))
    width = int(value[1:4])
    height = int(value[4:7])
    count = int(value[7:])
    return f"{name} {width} x " + _details(height, count)


def fast(items):
    """Reuse both complete names and independently formatted parts."""
    names = {}
    prefixes = {}
    details = {}
    result = []
    for item in items:
        product = item // 10_000
        name = names.get(product)
        if name is None:
            head, tail = divmod(product, 10_000_000)
            prefix = prefixes.get(head)
            if prefix is None:
                stock, width = divmod(head, 1000)
                prefix = prefixes[head] = f"{_material(stock)} {width} x "
            suffix = details.get(tail)
            if suffix is None:
                suffix = details[tail] = _details(*divmod(tail, 10_000))
            name = names[product] = prefix + suffix
        result.append(name)
    return tuple(result)
