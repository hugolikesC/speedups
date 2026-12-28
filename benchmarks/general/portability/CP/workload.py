"""Find the preferred press quote for a live 1,000-label order preview."""

from random import Random


_WIDTHS = (30, 40, 50, 60, 70, 80, 90, 100)
_HEIGHTS = (20, 30, 40)
_STOCKS = (1, 2, 3)
_INKS = (1, 2, 4)
_FINISHES = (0, 1, 2)
_OPTIONS = (_WIDTHS, _HEIGHTS, _STOCKS, _INKS, _FINISHES)


def project(row):
    """Encode the ordered dimensions, stock, ink count and finish."""
    return row[0] * 1000000 + row[1] * 1000 + row[2] * 100 + row[3] * 10 + row[4]


def special(rows, requests):
    """Index raw option tuples once, decoding only the requested codes."""
    first = {}
    for i, row in enumerate(rows):
        first.setdefault(row[:5], i)
    answers = []
    for code in requests:
        size, options = divmod(code, 1000)
        width, height = divmod(size, 1000)
        stock, rest = divmod(options, 100)
        inks, finish = divmod(rest, 10)
        answers.append(first.get((width, height, stock, inks, finish), -1))
    return tuple(answers)


def _quotes(pick):
    rows = []
    backlog = (1 + pick(4), 1 + pick(4))
    for width in _WIDTHS:
        for height in _HEIGHTS:
            for stock in _STOCKS:
                for inks in _INKS:
                    for finish in _FINISHES:
                        base = 1800 + width * height // 4 + stock * 160 + inks * 120
                        for press in (1, 2):
                            if press == 2 and (width > 60 or stock == 3 or inks == 4 or finish == 2):
                                continue
                            days = backlog[press - 1] + (finish != 0) + pick(2)
                            cents = base + 180 * finish + pick(300) - 100 * (press - 1)
                            rows.append((width, height, stock, inks, finish, press, days, cents))
    rows.sort(key=lambda row: (row[6], row[7], row[5]))
    return tuple(rows)


def _code(width, height, stock, inks, finish):
    # The order form submits a decimal option code, independent of the quotes.
    return int(f"{width:03d}{height:03d}{stock}{inks}{finish}")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    rows = _quotes(pick)
    positions = [pick(len(menu)) for menu in _OPTIONS]
    custom = 4 + pick(24)
    ordinary = []
    for step in range(33):
        # Try a custom cut once, then undo it. Other edits change one menu.
        if step and step not in (custom, custom + 1):
            field = pick(len(_OPTIONS))
            length = len(_OPTIONS[field])
            positions[field] = (positions[field] + 1 + pick(length - 1)) % length
        width, height, stock, inks, finish = (menu[i] for menu, i in zip(_OPTIONS, positions))
        if step == custom:
            width += 1
        ordinary.append(_code(width, height, stock, inks, finish))

    # A continuous drag submits even off-catalogue dimensions to the preview.
    start = _WIDTHS[pick(4)]
    fixed = tuple(menu[pick(len(menu))] for menu in _OPTIONS[1:])
    adverse = tuple(_code(start + delta, *fixed) for delta in range(33))
    return {"ordinary": (rows, tuple(ordinary)), "adverse": (rows, adverse)}
