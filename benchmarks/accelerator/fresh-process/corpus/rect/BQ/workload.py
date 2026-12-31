"""Width and nonspace character queries for Markdown table reviews."""

from itertools import chain, islice


_ROW_LIMIT = 65_535
_STOP = 2**31 - 1
_BANDS = ((0, 81), (81, 101), (101, 121), (121, _STOP))


def _divider(text):
    if "-" not in text:
        return False
    for cell in text.removeprefix("|").removesuffix("|").split("|"):
        rule = cell.strip().removeprefix(":").removesuffix(":")
        if not rule or rule.strip("-"):
            return False
    return True


def _table_lines(content):
    """Yield a start flag and the original source line for each visible row."""
    fence = ""
    header = None
    body = False
    for line in content.decode("utf-8-sig").splitlines():
        text = line.strip()
        if fence:
            if text.startswith(fence) and not text.strip(fence[0]):
                fence = ""
            continue
        if text.startswith(("```", "~~~")):
            fence = text[:len(text) - len(text.lstrip(text[0]))]
            header, body = None, False
            continue

        # Mask paired backslashes first so only unescaped pipes divide cells.
        text = text.replace("\\\\", "x").replace("\\|", "x")
        if "|" not in text or text == "|":
            header, body = None, False
            continue
        columns = text.count("|") + 1 - text.startswith("|") - text.endswith("|")
        if _divider(text):
            body = header is not None and header[0] == columns
            if body:
                yield True, header[1]
            header = None
        elif body:
            yield False, line
        else:
            header = (columns, line)


def build(docs):
    """Prioritize pages cited by the most distinct other documents."""
    incoming = [0] * len(docs)
    for source, (_, _, links) in enumerate(docs):
        for target in dict.fromkeys(links):
            if target != source:
                incoming[target] += 1
    order = sorted(range(len(docs)), key=lambda i: (-incoming[i], docs[i][0]))

    rows, pages, tables = [], [], []
    for i in order:
        page = table = len(rows)
        for first, line in _table_lines(docs[i][1]):
            if first and table < len(rows):
                tables.append((table, len(rows)))
                table = len(rows)
            width = min(len(line.expandtabs(4)), _STOP - 1)
            nonspace = min(sum(not c.isspace() for c in line), width)
            rows.append((width, nonspace))
            if len(rows) == _ROW_LIMIT:
                break
        if page < len(rows):
            pages.append((page, len(rows)))
            tables.append((table, len(rows)))
        if len(rows) == _ROW_LIMIT:
            break

    if not rows:
        return (), ()
    panels = (
        (start, min(start + 40, right))
        for left, right in tables if right - left > 40
        for start in range(left, right, 40)
    )
    windows = dict.fromkeys(chain(((0, len(rows)),), pages, tables, panels))
    requests = tuple(
        (left, right, lo, hi)
        for left, right in islice(windows, 1024 // len(_BANDS))
        for lo, hi in _BANDS
    )
    return tuple(rows), requests
