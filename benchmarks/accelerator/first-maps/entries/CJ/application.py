"""Full-width strip cutting for rectangular fabric panels."""

from functools import cache


def label():
    return "Stage workshop fabric panel yield"


def unique(seed, n):
    """Encode remnant width, length and panel scale in millimetres."""
    orders = []
    start = seed * 73_712_337
    for i in range(n):
        # Odd stride visits each 30-bit code once before repeating.
        code = (start + i * 118_381_251) % (1 << 30)
        width = 220 + code % 1024
        length = 256 + (code // 1024) % 8192
        scale = 48 + (code >> 23)
        # A blank scale field selects the workshop's 100 mm template.
        orders.append(width * 100_000_000 + length * 10_000 + (0 if scale == 100 else scale))
    return tuple(orders)


def convert(item):
    """Try each possible number of tall strips, filling the rest with short ones."""
    stock, scale = divmod(item, 10_000)
    width, length = divmod(stock, 10_000)
    scale = scale or 100
    w = width // scale
    h = length // scale
    short = w // 3
    tall = w // 2
    if not short:
        return h // 3 * tall
    best = 0
    for count in range(h // 3 + 1):
        remaining = h - 3 * count
        panels = count * tall + (remaining // 2) * short
        if panels > best:
            best = panels
    return best


def fast(items):
    """Use the exchange of three short strips for two tall ones."""
    def yield_for(item):
        stock, scale = divmod(item, 10_000)
        width, length = divmod(stock, 10_000)
        scale = scale or 100
        h = length // scale
        if h < 2:
            return 0
        w = width // scale
        short = w // 3
        tall = w // 2
        if 3 * short >= 2 * tall:
            # At most one tall strip is needed, to use odd leftover length.
            return (h // 2) * short + (tall - short if h % 2 else 0)

        count, rest = divmod(h, 3)
        if rest == 1:
            # Replacing one tall strip frees room for two short strips.
            return count * tall + max(0, 2 * short - tall)
        return count * tall + (short if rest == 2 else 0)

    if len(items) >= 32:
        yield_for = cache(yield_for)
    return tuple(map(yield_for, items))
