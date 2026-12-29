"""Turn print queue tickets into labels for packs of cut sheet stock."""


def label():
    return "Print labels for cut sheet packs"


def _letters(number, width):
    code = bytearray(width)
    for i in range(width - 1, -1, -1):
        number, digit = divmod(number, 26)
        code[i] = 65 + digit
    return bytes(code)


def make(seed, n, k):
    if not n:
        return ()
    shades = ("ivory", "sand", "slate", "blue", "red", "white", "black", "green")
    stocks = ("mat_board", "poster_card", "craft_paper", "mount_board")
    packs = (2, 4, 5, 8, 10, 12, 20, 25)
    products = []
    for j in range(k):
        size = (509 * j + seed) % 16384
        width = 50 + 5 * (size % 128)
        length = 750 + 5 * (size // 128)
        shade = shades[(seed + j) % len(shades)]
        stock = stocks[(seed + j // len(shades)) % len(stocks)]
        pack = packs[(seed + 3 * j) % len(packs)]
        description = f"{shade}_{stock}:{width}*{length}@{pack}"
        products.append(description.encode("ascii"))
    run = _letters(seed, 7) + b"-"
    return tuple(run + _letters(i, 3) + b"/" + products[i % k] for i in range(n))


def prepare(item):
    """Remove the routing code and decode the product specification."""
    return item[12:].decode("ascii")


def finish(value):
    """Format the stock name, dimensions in millimetres and pack size."""
    return (value.replace("_", " ").title()
            .replace(":", " - ").replace("*", " x ").replace("@", " mm - pack of "))


def _print_lines(data):
    labels = (data.title().replace(b":", b" - ").replace(b"*", b" x ")
              .replace(b"@", b" mm - pack of "))
    return labels.decode("ascii").split("\n")


def fast(items):
    if not items:
        return ()
    # Only routing codes contain capitals, hyphens or slashes. A newline
    # cannot occur in a ticket and separates words during title casing.
    spaces = bytes.maketrans(b"_", b" ")
    data = b"\n".join(items).translate(spaces, b"ABCDEFGHIJKLMNOPQRSTUVWXYZ-/")
    # Discard partial lines at the cuts. The sample only selects a path.
    sample = data[:2048].split(b"\n")[:-1]
    if len(data) >= 4096:
        sample += data[-2048:].split(b"\n")[1:]
    kinds = len(set(sample))
    if len(sample) - kinds < 3:
        return tuple(_print_lines(data))

    if kinds == 1:
        # Prove repetition over every byte, accounting for the final
        # line's missing newline, before copying a single rendered label.
        stride = len(sample[0]) + 1
        copies, remainder = divmod(len(data) + 1, stride)
        if not remainder and data[stride:] == data[:-stride]:
            return (_print_lines(sample[0])[0],) * copies

    lines = data.split(b"\n")
    distinct = dict.fromkeys(lines)
    labels = _print_lines(b"\n".join(distinct))
    lookup = dict(zip(distinct, labels))
    return tuple(map(lookup.__getitem__, lines))
