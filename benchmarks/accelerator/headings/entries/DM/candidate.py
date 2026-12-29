"""Extract headings in source order, respecting backtick and tilde fences."""
import re


# A literal starts each branch. Consume horizontal padding before capturing.
_LINES = re.compile(
    r"\n {0,3}(##{0,5}(?=[ \t\n]|\Z)|```+|~~~+)[ \t]*([^\n]*)"
)


def _trim(title):
    title = title.rstrip(" \t")
    if title and title[-1] == "#":
        bare = title.rstrip("#")
        if not bare or bare[-1] in " \t":
            return bare.rstrip(" \t")
    return title


def headings(text):
    last = text.rfind("#")
    if last < 0:
        return ()

    rows = []
    start = 0
    # Handle a common first line without copying the whole document.
    if text.startswith("# "):
        start = text.find("\n", 2)
        if start < 0:
            start = len(text)
        rows.append((1, _trim(text[2:start].lstrip(" \t"))))
        if last < start:
            return tuple(rows)
    elif text[0] in " #`~":
        text = "\n" + text
        last += 1

    # No later line can be a heading. At this boundary, end and LF agree.
    stop = text.find("\n", last)
    if stop < 0:
        stop = len(text)
    fence = ""
    for mark, title in _LINES.findall(text, start, stop):
        if fence:
            if not title and mark.startswith(fence):
                fence = ""
        elif mark[0] == "#":
            if title and title[-1] in " \t#":
                title = _trim(title)
            rows.append((len(mark), title))
        else:
            fence = mark
    return tuple(rows)
