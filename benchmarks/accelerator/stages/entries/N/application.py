"""Turn individual print tickets into labels for rolls of craft vinyl."""


def label():
    return "Roll labels with product names and metric sizes"


def make(seed, n, k):
    shades = ("Ocean", "Clay", "Pine", "Mint", "Rust", "Stone", "Sand", "Ink",
              "Gold", "Lilac", "Slate", "Copper", "Teal", "Cream", "Sky", "Snow")
    finishes = ("matte", "gloss", "satin", "textured")
    tickets = []
    for i in range(n):
        serial = (seed - 1) * 10000 + i + 1
        cycle, style = divmod(seed - 1 + i % k, 64)
        finish_id, shade_id = divmod(style, 16)
        size = (cycle + style) % 128
        width_mm = 100 + 50 * (size % 16)
        length_cm = 75 * (1 + size // 16)
        name = f"{shades[shade_id]} {finishes[finish_id]} vinyl"
        tickets.append(f"{serial:014d}|{width_mm:04d}x{length_cm:04d}|{name}")
    return tuple(tickets)


def prepare(item):
    # The 14-digit ticket and separator are for tracking the print run.
    return item[15:]


def finish(value):
    size, name = value.split("|", 1)
    width, length = size.split("x")
    metres, centimetres = divmod(int(length), 100)
    return f"{name.upper()} / {int(width)} mm x {metres}.{centimetres:02d} m"


def fast(items):
    labels, sizes = {}, {}
    out = []
    for ticket in items:
        value = ticket[15:]
        text = labels.get(value)
        if text is None:
            size, _, name = value.partition("|")
            suffix = sizes.get(size)
            if suffix is None:
                # Four digits of centimetres put the decimal before the last two.
                width = size[:4].lstrip("0") or "0"
                metres = size[5:7].lstrip("0") or "0"
                suffix = f" / {width} mm x {metres}.{size[7:]} m"
                sizes[size] = suffix
            text = name.upper() + suffix
            labels[value] = text
        out.append(text)
    return tuple(out)
