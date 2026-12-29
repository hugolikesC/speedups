# Index headings with a short path for pages with few possible markers.
import re

_MARKERS = re.compile(r"\n {0,3}(#{1,6}(?![^ \t\n])|`{3,}|~{3,})(.*)")


def _title(raw):
    title = raw.strip(" \t")
    if title.endswith("#"):
        body = title.rstrip("#")
        if not body or body[-1] in " \t":
            return body.rstrip(" \t")
    return title


def _scan(text, start=0, first=()):
    # A nonzero start points at a newline outside any fence.
    if not start and text[0] in " #`~":
        text = "\n" + text
    rows = list(first)
    fence = ""
    for mark, tail in _MARKERS.findall(text, start):
        if fence:
            if mark.startswith(fence) and not tail.strip(" \t"):
                fence = ""
        elif mark[0] == "#":
            rows.append((len(mark), _title(tail)))
        else:
            fence = mark
    return tuple(rows)


def _skip_fragments(text, pos):
    # A line whose first hash follows a non-space cannot be a heading.
    # Limit lookups so a list of links soon switches to the full scanner.
    for _ in range(4):
        stop = text.find("\n", pos)
        if stop < 0:
            return -1
        pos = text.find("#", stop)
        if pos < 0 or text[pos - 1] in " \n":
            break
    return pos


def headings(text):
    pos = text.find("#")
    if pos < 0:
        return ()
    if pos and text[pos - 1] not in " \n":
        pos = _skip_fragments(text, pos)
        if pos < 0:
            return ()
    stop = text.find("\n", pos)
    if stop < 0:
        stop, later = len(text), -1
    else:
        later = text.find("#", stop)
        if later >= 0 and text[later - 1] not in " \n":
            later = _skip_fragments(text, later)

    # No earlier line can be a heading. It could still open a fence.
    if pos:
        line = text.rfind("\n", 0, pos) + 1
        indent = pos - line
        if indent > 3 or (indent and text[line:pos].strip(" ")):
            return () if later < 0 else _scan(text)
        if line and (text.find("`", 0, line) >= 0 or text.find("~", 0, line) >= 0):
            return _scan(text if later >= 0 else text[:stop])

    end = pos + 1
    while end < stop and end - pos < 6 and text[end] == "#":
        end += 1
    first = ()
    if end == stop or text[end] in " \t":
        first = ((end - pos, _title(text[end + 1:stop])),)
    if later < 0:
        return first
    return _scan(text, stop, first)
