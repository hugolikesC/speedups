"""A four-row label printer with eager wrapping and continuous paper feed."""

from random import Random


PAD, TEXT, WIDE, LINE, FORM = 0, 1, 2, 3, 4
HEIGHT = 4
ROW_COST = 4
PAGE_COST = 12


def _step(width, state, symbol):
    row, col = divmod(state, width)
    first_row = row
    ink = 0
    if symbol == FORM:
        row, col = HEIGHT, 0
    elif symbol == LINE:
        row, col = row + 1, 0
    else:
        size = 2 if symbol == WIDE else 1
        if col + size > width:
            row, col = row + 1, 0
        col += size
        if col == width:
            row, col = row + 1, 0
        if symbol != PAD:
            ink = size
    cost = ink + ROW_COST * (row - first_row)
    if row == HEIGHT:
        row = 0
        cost += PAGE_COST
    return row * width + col, cost


def _spec(width):
    nexts, costs = [], []
    for state in range(HEIGHT * width):
        targets, charges = zip(*(_step(width, state, b) for b in range(5)))
        nexts.append(targets)
        costs.append(charges)
    return tuple(nexts), tuple(costs)


def cases(seed):
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    width = 18 + pick(4)
    page = width * HEIGHT
    requests = []
    for i in range(80):
        start = (0, page - 1)[i] if i < 2 else pick(page)
        runs = [(FORM, 0)] if i == 0 else []
        # Two batches on a sparse roll. Each starts after a long blank span.
        for _ in range(2):
            for j in range(1 + pick(4)):
                gap = pick(2 * width)
                if j == 0:
                    gap += (10 + pick(21)) * page
                runs.append((PAD, gap))
                runs.append((WIDE, 1 + pick(width)))
                runs.append((PAD, pick(width)))
                runs.append((TEXT, 1 + pick(3 * width)))
                if pick(4):
                    runs.append((LINE, 1 + pick(4)))
                    runs.append((TEXT, 1 + pick(2 * width)))
                if pick(4):
                    runs.append((FORM, 1 + pick(3)))
        requests.append((start, tuple(runs)))
    return {"label-printer": (_spec(width), requests)}


class _Printer:
    def __init__(self, spec):
        nexts, _ = spec
        self.page = len(nexts)
        self.width = nexts[0][LINE]

    def apply(self, request):
        start, runs = request
        width, page = self.width, self.page
        # Keep the absolute paper position so feeds can be billed just once.
        pos = start
        ink = 0
        for symbol, count in runs:
            if symbol == PAD:
                pos += count
            elif symbol == TEXT:
                pos += count
                ink += count
            elif symbol == WIDE:
                space = width - pos % width
                pos += 2 * count
                ink += 2 * count
                left = count - space // 2
                if left > 0:
                    pos += space % 2
                    # An odd line loses its last cell only if another glyph follows.
                    if width % 2:
                        pos += (left - 1) // (width // 2)
            elif count:
                stride = width if symbol == LINE else page
                pos += stride * count - pos % stride
        rows = pos // width - start // width
        pages, state = divmod(pos, page)
        return state, ink + ROW_COST * rows + PAGE_COST * pages


def special(spec):
    return _Printer(spec)
