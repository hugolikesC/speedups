"""Single-line shelf labels for packs of paper in a stationery shop."""

_HEADER = 16  # Ten-digit print job, hyphen, four-digit line number and bar.
_STOCK = (b"smooth  matte", b"satin", b"laid", b"fine linen",
          b"soft touch", b"silk", b"ribbed", b"light  grain")
_TINT = (b"cream", b"natural white", b"slate  blue", b"graphite",
         b"pearl grey", b"warm sand", b"cool grey", b"pale yellow")
_SIZES = ((105, 148), (148, 210), (210, 297), (297, 420),
          (176, 250), (250, 353), (216, 279), (305, 305))
_WEIGHTS = (80, 90, 100, 120, 140, 160, 180, 200)
_PACKS = (25, 40, 100, 250)


def label():
    return "Paper shelf labels with prices per hundred sheets"


def make(seed, n, k):
    if not n:
        return ()
    products = []
    for r in range(k):
        sku = seed + 5851 * r
        q, stock = divmod(sku, len(_STOCK))
        q, tint = divmod(q, len(_TINT))
        q, size = divmod(q, len(_SIZES))
        q, weight = divmod(q, len(_WEIGHTS))
        sheets = _PACKS[q % len(_PACKS)]
        width, height = _SIZES[size]
        gsm = _WEIGHTS[weight]
        # Packaging charge plus paper priced by mass, rounded to cents.
        rate = 1800 + 100 * stock
        mass_micrograms = width * height * gsm * sheets
        cents = 95 + (mass_micrograms * rate + 500_000_000) // 1_000_000_000
        products.append(b"P%010d|%s/%s|%dx%d@%d|%d@%d" % (
            sku, _STOCK[stock], _TINT[tint], width, height, gsm, sheets, cents))
    return tuple(b"%010d-%04d|" % (seed, i + 1) + products[i % k] for i in range(n))


def prepare(item):
    """Remove the print job and line number, leaving the product record."""
    return item[_HEADER:]


def _heading(field):
    stock, tint = field.split(b"/")
    name = b" ".join(stock.split()).upper()
    color = b" ".join(tint.split()).title()
    return (name + b" / " + color).ljust(28)


def _format(field):
    size, gsm = field.split(b"@")
    return size.replace(b"x", b" x ") + b" mm, " + gsm.rjust(3) + b" gsm"


def _price(field):
    quantity, amount = field.split(b"@")
    sheets = int(quantity)
    cents = int(amount)
    hundred = (100 * cents + sheets // 2) // sheets
    return b"%3d sheets  $%d.%02d ($%d.%02d/100)" % (
        sheets, *divmod(cents, 100), *divmod(hundred, 100))


def finish(value):
    sku, name, spec, offer = value.split(b"|")
    return b" | ".join((sku, _heading(name), _format(spec), _price(offer)))


def fast(items):
    """Share complete labels and their independently formatted columns."""
    labels = {}
    headings = {}
    formats = {}
    prices = {}
    output = []
    for item in items:
        value = item[_HEADER:]
        line = labels.get(value)
        if line is None:
            sku, name, spec, offer = value.split(b"|")
            title = headings.get(name)
            if title is None:
                headings[name] = title = _heading(name)
            paper = formats.get(spec)
            if paper is None:
                formats[spec] = paper = _format(spec)
            price = prices.get(offer)
            if price is None:
                prices[offer] = price = _price(offer)
            labels[value] = line = b" | ".join((sku, title, paper, price))
        output.append(line)
    return tuple(output)
