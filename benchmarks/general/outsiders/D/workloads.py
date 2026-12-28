"""Count covered pixels in print masks after ordered edits, using byte ranges."""

from random import Random


def label():
    return ("Print mask coverage after brush strokes and spacing changes",
            "Zoomed mask cleanup with scattered pixel corrections")


def cases(seed):
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    width, height = 128, 80
    page = bytearray(width * height)
    # Overlapping rectangular marks on a transparent backing.
    for _ in range(28):
        w, h = 4 + pick(32), 2 + pick(12)
        x, y = 2 + pick(width-w-3), 2 + pick(height-h-3)
        ink = bytes([1 + pick(255)]) * w
        for line in range(y, y+h):
            a = line * width + x
            page[a:a+w] = ink
    initial = bytes(page)

    # Review a broad horizontal band after each group of layout changes.
    layout = [((), 3*width, (height-3)*width)]
    for step in range(1, 9):
        edits = []
        if step in (2, 5, 7):
            a = (height//3 + pick(height//3)) * width
            if step == 2:
                b, patch = a, bytes(2*width)
            elif step == 5:
                b, patch = a+width, b""
            else:
                # A horizontal rule with a blank row on either side.
                b = a+width
                patch = bytes(width+4) + b"\xff"*(width-8) + bytes(width+4)
            edits.append((a, b, patch))
            page[a:b] = patch
            height = len(page) // width

        for _ in range(1 + pick(2)):
            w, h = 5 + pick(23), 1 + pick(4)
            x, y = pick(width-w+1), 5 + pick(height-h-9)
            shade = 0 if page[y*width+x] else 1 + pick(255)
            stripe = bytes([shade]) * w
            for line in range(y, y+h):
                a = line * width + x
                if page[a:a+w] != stripe:
                    edits.append((a, a+w, stripe))
                    page[a:a+w] = stripe
        layout.append((tuple(edits), (2+pick(4))*width, (height-2-pick(4))*width))

    # A separate pass on the same source under magnification. Move the
    # viewport a few rows and touch up pinholes and isolated specks.
    page = bytearray(initial)
    height = len(page) // width
    depth = 10
    top = 10 + pick(height-depth-19)
    detail = [((), top*width, (top+depth)*width)]
    for _ in range(8):
        top = min(height-depth, max(0, top + pick(5)-2))
        edits = []
        for _ in range(6 + pick(5)):
            a = top*width + pick(depth*width)
            page[a] = 0 if page[a] else 1 + pick(255)
            edits.append((a, a+1, bytes([page[a]])))
        detail.append((tuple(edits), top*width, (top+depth)*width))

    return {"ordinary": ("rejects", initial, tuple(layout)),
            "adverse": ("rejects", initial, tuple(detail))}


def special(payload):
    """Keep the number of transparent pixels in one movable interval."""
    kind, initial, jobs = payload
    if kind != "rejects":
        raise ValueError("Expected the nonzero byte count operation")
    if jobs and len(jobs[0]) == 5:
        jobs = ((((a, b, patch),), lo, hi) for a, b, patch, lo, hi in jobs)
    data = bytearray(initial)
    left = right = clear = 0
    answers = []
    for edits, lo, hi in jobs:
        budget = hi-lo
        for a, b, patch in edits:
            size = len(patch)
            if size == 1 and b == a+1:
                value = patch[0]
                if left <= a < right:
                    clear += (value == 0) - (data[a] == 0)
                data[a] = value
                continue

            if left < right:
                if b <= left:
                    shift = size - (b-a)
                    left += shift
                    right += shift
                elif a < right:
                    # Preserve the two surviving sides plus the whole patch.
                    x, y = max(a, left), min(b, right)
                    budget -= y-x + size
                    if budget <= 0:
                        left = right = 0
                    else:
                        clear += patch.count(0) - data.count(0, x, y)
                        left = min(a, left)
                        right = max(b, right) + size - (b-a)
            data[a:b] = patch

        # If the two boundaries are cheap to adjust, the ranges overlap.
        if left >= right or abs(lo-left) + abs(hi-right) >= budget:
            clear = data.count(0, lo, hi)
        else:
            if lo < left:
                clear += data.count(0, lo, left)
            elif lo > left:
                clear -= data.count(0, left, lo)
            if hi > right:
                clear += data.count(0, right, hi)
            elif hi < right:
                clear -= data.count(0, hi, right)
        answers.append(hi-lo-clear)
        left, right = lo, hi
    return tuple(answers)
