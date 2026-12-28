"""Place scanned pages on physical sheets in a mixed print queue."""

from random import Random


def compute(row):
    """Return quarter turns, origin, raster dimensions and clipping flags."""
    left, top = row[7], row[8]
    width = row[4] - left - row[9]
    height = row[5] - top - row[10]
    binding = row[11]
    if binding:
        gutter = row[12]
        if binding == 1:
            width -= gutter
            if row[13] == 0:
                left += gutter
        else:
            height -= gutter
            if row[13] == 0:
                top += gutter

    # Physical dimensions in inches share the denominator xppi * yppi.
    xppi, yppi = row[2], row[3]
    x, y = row[0] * yppi, row[1] * xppi
    turn = row[14]
    if turn == 2:
        turn = int((x - y) * (width - height) < 0)
    if turn:
        x, y = y, x

    mode = row[15]
    fit = mode == 2
    if not fit:
        dpi = row[6]
        divisor = xppi * yppi
        raw_width, raw_height = x * dpi, y * dpi
        fit = mode == 1 and (raw_width > width * divisor or raw_height > height * divisor)
    if fit:
        if x * height >= y * width:
            w, h = width, max(1, width * y // x)
        else:
            w, h = max(1, height * x // y), height
    else:
        w, h = max(1, raw_width // divisor), max(1, raw_height // divisor)

    flags = int(w > width) + 2 * int(h > height)
    return turn, left + (width - w) // 2, top + (height - h) // 2, w, h, flags


def special(rows, requests):
    """Keep the two most recent distinct tickets for simplex or duplex runs."""
    last = other = answer = previous = None
    results = []
    for row in rows:
        if row != last:
            current = previous if row == other else compute(row)
            other, previous = last, answer
            last, answer = row, current
        results.append(answer)
    return tuple(results)


def cases(seed):
    draw = Random(seed).random

    def pick(options):
        return options[int(draw() * len(options))]

    def dots(tenths_mm, dpi):
        return (tenths_mm * dpi + 127) // 254

    # Ticket dimensions originate in tenths of a millimetre.
    stock = ((2100, 2970), (2159, 2794), (1480, 2100), (2159, 3556))
    scans = ((200, 200), (300, 300), (400, 400), (600, 600), (200, 100))
    printers = ((300, 32, 40, 32, 50), (600, 40, 30, 45, 50), (600, 25, 25, 25, 25))

    def batch(size, individual):
        rows = []
        while len(rows) < size:
            # Each incoming document carries one scan and output profile.
            xppi, yppi = pick(scans)
            dpi, l, t, r, b = pick(printers)
            pw, ph = pick(stock)
            sw, sh = pick(stock)
            if draw() < 0.2:
                pw, ph = ph, pw
            if draw() < 0.25:
                sw, sh = sh, sw
            paper = (dots(pw, dpi), dots(ph, dpi), dpi, dots(l, dpi),
                     dots(t, dpi), dots(r, dpi), dots(b, dpi))
            binding = pick((0, 0, 1, 1, 2))
            gutter = dots(pick((60, 80, 120)), dpi) if binding else 0
            duplex = draw() < 0.65
            turn = pick((0, 1, 2, 2, 2))
            mode = pick((0, 1, 1, 2, 2))
            pages = 1 if individual else 3 + int(draw() * 15)
            for page in range(min(pages, size - len(rows))):
                w, h = sw, sh
                if draw() < 0.1:
                    w, h = h, w
                if individual or draw() < 0.15:
                    # Automatic edge detection removes varying strips of paper.
                    w -= int(draw() * 150)
                    h -= int(draw() * 200)
                face = page % 2 if duplex else 0
                scan = (dots(w, xppi), dots(h, yppi), xppi, yppi)
                rows.append(scan + paper + (binding, gutter, face, turn, mode))
        return tuple(rows), ()

    size = 320 + int(draw() * 97)
    return {"ordinary": batch(size, False), "adverse": batch(size, True)}
