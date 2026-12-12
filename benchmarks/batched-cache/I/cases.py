"""Two generated application streams. Each request ID is its exact input text."""
from random import Random
import re


# One line of a query editor. Multi-line tokens are outside this dialect.
_TOKEN = re.compile(
    r"""(--.*)|('(?:[^']|'')*')|("(?:""|[^"])*")|"""
    r"""([0-9]+(?:\.[0-9]+)?)|([a-zA-Z_][a-zA-Z_0-9]*)"""
)
_STYLE = (None, b"C", b"S", b"I", b"N", b"I")
_KEYWORDS = frozenset(
    "AND AS BETWEEN BY CASE DESC ELSE END FROM GROUP HAVING IN JOIN LIMIT "
    "ON ORDER SELECT THEN WHEN WHERE".split()
)


def highlight(line):
    """Return one ASCII style byte per Unicode character."""
    styles = bytearray(b"." * len(line))
    for match in _TOKEN.finditer(line):
        kind = match.lastindex
        tag = _STYLE[kind]
        if kind == 5 and match[0].upper() in _KEYWORDS:
            tag = b"K"
        start, end = match.span()
        styles[start:end] = tag * (end - start)
    return bytes(styles)


def _threshold(rng):
    return f"HAVING SUM(o.units * o.price) > {rng.randrange(10, 900)}.50"


def _editor(rng):
    lines, editable = [], []
    areas = ("Harbour", "North -- Gate", "Mill''s End", "Café", "West")
    for report in range(1, 10):
        area = rng.choice(areas)
        month = rng.randrange(1, 11)
        status = rng.choice(("packed", "shipped", "received"))
        lines.extend([
            f"-- Region totals, report {report}",
            "SELECT",
            '    s.region AS "sales region",',
            "    SUM(o.units * o.price) AS gross,",
            f"    SUM(CASE WHEN o.status = '{status}' THEN o.units ELSE 0 END) AS units,",
            '    AVG(o.price) AS "mean ""price"""',
            f"FROM orders_{report} AS o",
            "JOIN sites AS s ON s.id = o.site_id",
            f"WHERE o.month_id BETWEEN {month} AND {month + 2}",
            f"  AND s.region IN ('{area}', 'South')",
            "GROUP BY s.region",
        ])
        editable.append(len(lines))
        lines.extend([_threshold(rng), "ORDER BY gross DESC", "LIMIT 25;", ""])

    # Five views of the notebook, each with a stable height for six frames.
    # Replacing a line leaves the earlier frame snapshots intact.
    batches = []
    for height in (12, 22, 18, 27, 14):
        top = rng.randrange(len(lines) - height + 1)
        for frame in range(6):
            if frame:
                top += rng.choice((-4, -2, 0, 1, 2, 3, 4, 5))
                top = max(0, min(top, len(lines) - height))
            if frame == 3:
                for i in editable:
                    if top <= i < top + height:
                        lines[i] = _threshold(rng)
                        break
            batches.append(lines[top:top + height])
    return batches


def page_count(text):
    """Count distinct pages in a valid comma list of pages and inclusive ranges."""
    if "," not in text:
        left, dash, right = text.partition("-")
        return int(right) - int(left) + 1 if dash else 1
    spans = []
    for part in text.split(","):
        left, dash, right = part.partition("-")
        first = int(left)
        spans.append((first, int(right) if dash else first))
    spans.sort()
    total = last = 0
    for first, end in spans:
        if end > last:
            total += end - max(last, first - 1)
            last = end
    return total


def _selection(rng):
    # A short form or a cover followed by selections from a longer report.
    if rng.randrange(3):
        return rng.choice(("1", "1", "1", "2", "3", "1-2", "1-3", "2-4"))
    start = rng.randrange(5, 241)
    width = rng.randrange(2, 13)
    parts = ["1", f"{start}-{start + width}"]
    for _ in range(rng.randrange(2, 8)):
        if rng.randrange(3):
            page = rng.randrange(2, 251)
        else:
            page = start + rng.randrange(width + 1)
        size = rng.choice((0, 0, 0, 1, 2, 4, 7))
        parts.append(f"{page}-{page + size}" if size else str(page))
    return ",".join(parts)


def cases(seed):
    """Yield independent streams of query editor frames and print queue previews."""
    yield "i-highlights", highlight, _editor(Random(seed))
    rng = Random(seed + 1)
    batches = [[_selection(rng) for _ in range(rng.randrange(24, 45))] for _ in range(45)]
    yield "i-pages", page_count, batches
