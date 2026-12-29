"""Render page links for a fixed-width index of document design manuals."""


def label():
    return "Page links in a document layout reference index"


def make(seed, n, k):
    if not n:
        return ()
    projects = (b"booklets", b"field-guides", b"annual-reports", b"magazines",
                b"reference-manuals", b"newsletters", b"exhibit-guides", b"catalogues")
    sections = (
        b"page-size-and-bleed", b"columns-and-gutters", b"running-heads",
        b"aligning-figures-across-facing-pages", b"side-notes",
        b"captions-and-figure-numbers", b"tables-across-page-breaks",
        b"contents-and-index-pages",
    )
    targets = []
    for j in range(k):
        # Walk a shelf of 32 volumes, each with eight 32-page sections.
        book, leaf = divmod((seed + 173 * j) % (32 * 256), 256)
        volume = (seed // 8192 + book) % 99 + 1
        section = leaf // 32
        first = leaf + 1
        extra = (seed // 256 + volume + 3 * leaf + leaf // 8) % 4
        last = min(first + extra, (section + 1) * 32)
        project = projects[(volume - 1) % len(projects)]
        targets.append(b"%04d-%04d|%02d|%s/%s" %
                       (first, last, volume, project, sections[section]))
    return tuple(b"%010d|" % (seed + i) + targets[i % k] for i in range(n))


def prepare(item):
    # The ten-digit source link number and separator are not displayed.
    return item[11:]


def _digit(d, unit, half, full):
    if d == 9:
        return unit + full
    if d == 4:
        return unit + half
    return (half if d >= 5 else b"") + unit * (d % 5)


def _heading(path):
    tens, ones = divmod(int(path[:2]), 10)
    volume = _digit(tens, b"X", b"L", b"C") + _digit(ones, b"I", b"V", b"X")
    title = path[3:].replace(b"-", b" ").replace(b"/", b" / ").title()
    text = b"Vol. " + volume + b"  " + title
    if len(text) > 54:
        # Keep whole words and reserve three columns for the ellipsis.
        text = text[:52].rpartition(b" ")[0].rstrip(b" /") + b"..."
    return (text + b" ").ljust(56, b".")


def _pages(span):
    first = span[:4].lstrip(b"0")
    last = span[5:].lstrip(b"0")
    if first == last:
        text = b" p. " + first
    else:
        text = b" pp. " + first + b"-" + last
    return text.rjust(16, b".")


def finish(value):
    return _heading(value[10:]) + _pages(value[:9])


def fast(items):
    rows = {}
    headings = {}
    pages = {}
    output = []
    for item in items:
        target = item[11:]
        row = rows.get(target)
        if row is None:
            path = target[10:]
            left = headings.get(path)
            if left is None:
                headings[path] = left = _heading(path)
            span = target[:9]
            right = pages.get(span)
            if right is None:
                pages[span] = right = _pages(span)
            rows[target] = row = left + right
        output.append(row)
    return tuple(output)
