"""Cut rectangular lighting panels from a roll of diffusion film."""

from math import gcd


def label():
    return "Studio diffusion panel yield per stock roll"


def unique(seed, n):
    widths = (760, 900, 1000, 1100, 1200, 1370, 1520, 1800)
    tickets = []
    for i in range(n):
        design = seed + i // 8
        width = widths[(seed + i) % 8]
        a = 300 + 15 * ((design + seed // 8) % 32)
        b = 100 + 5 * ((7 * design + seed // 256) % 32)
        gap = (design + seed // 8192) % 8
        length = 750 + (1877 * i + 233 * seed + seed // 65536) % 16384
        tickets.append(b"%d %d %d %d %d" % (width, a, b, gap, length))
    return tuple(tickets)


def convert(item):
    width, a, b, gap, length = map(int, item.split())
    width += gap
    length += gap
    a += gap
    b += gap
    if a < b:
        a, b = b, a
    tall = width // b
    short = width // a
    if not short:
        return (length // a) * tall
    best = (length // b) * short
    if tall == short:
        return best
    # Try each tall band count and fill the remaining length with short bands.
    cut = 0
    while length >= a:
        length -= a
        cut += tall
        total = cut + (length // b) * short
        if total > best:
            best = total
    return best


def fast(items):
    plans = {}
    answers = dict.fromkeys(items)
    for ticket in answers:
        setup, _, raw_length = ticket.rpartition(b" ")
        plan = plans.get(setup)
        if plan is None:
            width, a, b, gap = map(int, setup.split())
            width += gap
            a += gap
            b += gap
            p, q = width // b, width // a
            # Prefer bands of height a, giving at least as many panels per mm.
            if p * b < q * a:
                a, b, p, q = b, a, q, p
            choices = []
            if q:
                limit = min(p // gcd(p, q), a // gcd(a, b))
                for count in range(1, limit):
                    used = count * b
                    displaced, need = divmod(used, a)
                    gain = count * q - displaced * p
                    if gain > 0:
                        choices.append((gain, need, used))
                choices.sort(reverse=True)
            plan = plans[setup] = a, p, gap, choices
        height, per_band, gap, choices = plan
        available = int(raw_length) + gap
        rows, slack = divmod(available, height)
        best = rows * per_band
        for gain, need, used in choices:
            if need <= slack and used <= available:
                best += gain
                break
        answers[ticket] = best
    return tuple(map(answers.__getitem__, items))
