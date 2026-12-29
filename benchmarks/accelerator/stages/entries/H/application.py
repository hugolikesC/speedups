"""Turn carton scan records into metric shelf labels."""


def label():
    return "Metric carton labels with volume and gross weight"


def _specification(seed, residue):
    # Four footprints and four heights. Fill weights vary within each size.
    style = (residue + seed) % 16
    depth, base = divmod(style, 4)
    length = 250 + 85 * base
    width = 180 + 55 * base
    height = 75 + 50 * depth
    fill = (residue // 16 + 37 * style + seed) % 512
    tare = 180 + 45 * base + 20 * depth + seed % 5
    grams = tare + 5 * (base + 1) * fill
    return f"{length:04d},{width:04d},{height:04d},{grams:05d}"


def make(seed, n, k):
    if not n:
        return ()
    specs = tuple(_specification(seed, i) for i in range(k))
    first = 10000 * seed + 1
    return tuple(f"C{first + i:014d} {specs[i % k]}" for i in range(n))


def prepare(item):
    """Extract the fixed-width ASCII specification shared by like cartons."""
    return item[-20:].encode("ascii")


def _size(length, width, height):
    # One centilitre is 10,000 cubic millimetres. Round half up.
    cl = (length * width * height + 5000) // 10000
    return (f"{length // 10}.{length % 10} x {width // 10}.{width % 10} x "
            f"{height // 10}.{height % 10} cm, {cl // 100}.{cl % 100:02d} L")


def finish(value):
    """Show dimensions in centimetres, outside volume in litres and gross kg."""
    length, width, height, grams = map(int, value.split(b","))
    kg, fraction = divmod(grams, 1000)
    return f"{_size(length, width, height)}, {kg}.{fraction:03d} kg"


def fast(items):
    """Share the dimension calculation even across differently loaded cartons."""
    labels, sizes = {}, {}
    result = []
    for item in items:
        spec = item[-20:]
        line = labels.get(spec)
        if line is None:
            dimensions = spec[:14]
            caption = sizes.get(dimensions)
            if caption is None:
                length, width, height = map(int, dimensions.split(","))
                caption = sizes[dimensions] = _size(length, width, height)
            # Five digits of grams put the decimal after the second digit.
            whole = spec[16] if spec[15] == "0" else spec[15:17]
            line = labels[spec] = f"{caption}, {whole}.{spec[17:]} kg"
        result.append(line)
    return tuple(result)
