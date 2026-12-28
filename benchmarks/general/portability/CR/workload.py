"""Locate the first contents entry whose one-line fit changes during a margin edit."""

from random import Random


def project(row):
    level, number, title, page = row
    folio = 6 if page < 10 else 12 if page < 100 else 18 if page < 1000 else 24
    return 12 * level + (number + 5 if number else 0) + title + 18 + folio


def special(rows, requests):
    first = {}
    for index, row in enumerate(rows):
        first.setdefault(project(row), index)
    return tuple(first.get(width, -1) for width in requests)


def _document(pick, chapters, catalog):
    rows = []
    page = 1
    for chapter in range(1, chapters + 1):
        # A catalog ends with an appendix of longer descriptive titles.
        if not catalog:
            low, count = 50, 217
        elif chapter < chapters:
            low, count = 38, 124
        else:
            low, count = 200, 67
        label = 6 * len(str(chapter))
        rows.append((0, label, low + pick(count), page))
        for section in range(1, 8 + pick(4)):
            page += 1 + pick(2)
            section_label = label + 3 + 6 * len(str(section))
            rows.append((1, section_label, low + pick(count), page))
            for _ in range(2 + pick(2)):
                page += pick(3)
                sublabel = section_label + 9 if pick(5) else 0
                rows.append((2, sublabel, low + pick(count), page))
        page += 1
    return tuple(rows)


def _drag(pick, reverse):
    start = 376 + pick(8)
    end = start - 56 - pick(13)
    # Each requested threshold is the wider of two consecutive column widths.
    narrow = tuple(range(start, end, -1))
    if reverse:
        return narrow + tuple(range(end + 1, end + 13 + pick(7)))
    return narrow


def cases(seed):
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    manual = _document(pick, 18 + pick(5), False)
    adjust = _drag(pick, True)
    catalog = _document(pick, 24 + pick(6), True)
    narrow = _drag(pick, False)
    return {"ordinary": (manual, adjust), "adverse": (catalog, narrow)}
