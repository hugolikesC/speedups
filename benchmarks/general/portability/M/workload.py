"""Plan oriented photo tiles and select a source from catalog metadata."""

from random import Random


def compute(row):
    right = row[6]
    if right:
        w, h = right - row[4], row[7] - row[5]
    else:
        w, h = row[0], row[1]

    swap = (row[2] >= 5) != (row[3] & 1)
    if swap:
        w, h = h, w
    box_w, box_h = row[12], row[13]
    if w <= box_w and h <= box_h:
        tw, th = w, h
    elif box_w * h <= box_h * w:
        tw, th = box_w, max(1, h * box_w // w)
    else:
        tw, th = max(1, w * box_h // h), box_h

    # A stored preview can be rotated, but cannot reproduce crops or edits.
    if not right and not row[8]:
        pw = row[9]
        if pw:
            ph = row[10]
            if swap:
                pw, ph = ph, pw
            if pw >= tw and ph >= th:
                return w, h, tw, th, 1
            return w, h, tw, th, 2 if row[11] else 3
    return w, h, tw, th, 2 if row[11] else 0


def special(rows, requests):
    """Work in stored coordinates and rotate the final dimensions only once."""
    out = []
    for w, h, orientation, turns, x, y, right, bottom, edited, pw, ph, online, bw, bh, day in rows:
        if right:
            w, h = right - x, bottom - y
        rotate = (orientation > 4) != (turns & 1)
        if rotate:
            bw, bh = bh, bw
        if w <= bw and h <= bh:
            dw, dh = w, h
        elif bw * h > bh * w:
            dw, dh = w * bh // h or 1, bh
        else:
            dw, dh = bw, h * bw // w or 1

        if right or edited or not pw:
            source = 2 if online else 0
        elif dw <= pw and dh <= ph:
            source = 1
        else:
            source = 2 if online else 3
        if rotate:
            out.append((h, w, dh, dw, source))
        else:
            out.append((w, h, dw, dh, source))
    return tuple(out)


# Stored dimensions and the dimensions of the embedded preview copied on import.
_DEVICES = ((4032, 3024, 512, 384), (6000, 4000, 160, 107),
            (3840, 2160, 320, 180), (8256, 5504, 0, 0),
            (5472, 3648, 960, 640))
_BOXES = ((144, 112), (224, 168), (320, 180), (512, 512))
_ORIENTATION = (1, 1, 1, 1, 1, 3, 6, 6, 8)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def choose(items):
        return items[pick(len(items))]

    def activity(day, size, task):
        rows = []
        while len(rows) < size:
            device = choose(_DEVICES)
            orientation = choose(_ORIENTATION)
            bw, bh = choose(_BOXES)
            online = int(pick(10) != 0)
            for _ in range(min(size - len(rows), 1 + pick(8))):
                w, h, pw, ph = device
                exif = orientation
                if task == "archive":
                    # Already trimmed scans and stitched panoramas.
                    h = 900 + pick(1601)
                    w = h + pick(h * (5 if pick(4) == 0 else 1))
                    exif = 1
                    pw = choose((0, 160, 640))
                    ph = (pw * h + w // 2) // w

                turns = 1 + pick(3) if pick(12) == 0 else 0
                left = top = right = bottom = 0
                if pick(10) < (8 if task == "prints" else 1):
                    cw = w * (40 + pick(58)) // 100
                    ch = h * (40 + pick(58)) // 100
                    left, top = pick(w - cw + 1), pick(h - ch + 1)
                    right, bottom = left + cw, top + ch
                edited = int(pick(10) < (5 if task == "prints" else 1))
                rows.append((w, h, exif, turns, left, top, right, bottom,
                             edited, pw, ph, online, bw, bh, day))
        return tuple(rows)

    days = [activity(day, 22 + pick(19), "daily") for day in range(1, 10)]
    ordinary = tuple(row for batch in days for row in batch)
    days[5] += activity(6, 135 + pick(32), "archive")
    days[7] += activity(8, 154 + pick(36), "prints")
    adverse = tuple(row for batch in days for row in batch)
    return {"ordinary": (ordinary, ()), "adverse": (adverse, ())}
