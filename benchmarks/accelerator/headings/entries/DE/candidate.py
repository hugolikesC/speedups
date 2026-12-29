# Index headings using literal searches for possible marker lines.

def _starts_line(text, pos):
    if pos == 0:
        return True
    before = text[pos - 1]
    if before == "\n":
        return True
    return before == " " and (
        text.endswith(("\n ", "\n  ", "\n   "), 0, pos)
        or (pos <= 3 and text[:pos] == " " * pos)
    )


def _outside_fences(text, ticks, tildes):
    """Yield visible spans. Each search cursor moves only forward."""
    start = 0
    fence = ""
    minimum = 0
    while ticks >= 0 or tildes >= 0:
        pos = ticks if tildes < 0 or 0 <= ticks < tildes else tildes
        end = text.find("\n", pos)
        if end < 0:
            end = len(text)
        if _starts_line(text, pos):
            mark = text[pos]
            after = pos + 3
            while after < end and text[after] == mark:
                after += 1
            if not fence:
                if start < pos:
                    yield start, pos
                fence = mark
                minimum = after - pos
            elif (mark == fence and after - pos >= minimum
                  and not text[after:end].strip(" \t")):
                fence = ""
                start = end + 1

        # A later marker on this same line cannot start a fence.
        if 0 <= ticks < end:
            ticks = text.find("```", end + 1)
        if 0 <= tildes < end:
            tildes = text.find("~~~", end + 1)
    if not fence and start < len(text):
        yield start, len(text)


def headings(text):
    if "#" not in text:
        return ()
    find = text.find
    ticks = find("```") if "`" in text else -1
    tildes = find("~~~") if "~" in text else -1
    if ticks == tildes == -1:
        spans = ((0, len(text)),)
    else:
        spans = _outside_fences(text, ticks, tildes)

    rows = []
    for start, stop in spans:
        pos = find("#", start, stop)
        while pos >= 0:
            end = find("\n", pos, stop)
            if end < 0:
                end = stop
            if _starts_line(text, pos):
                after = pos + 1
                while after < end and text[after] == "#" and after - pos < 6:
                    after += 1
                if after == end or text[after] in " \t":
                    # Skip one separator so ordinary titles need only one slice.
                    title = text[after + 1:end].strip(" \t")
                    if title and title[-1] == "#":
                        bare = title.rstrip("#")
                        if not bare or bare[-1] in " \t":
                            title = bare.rstrip(" \t")
                    rows.append((after - pos, title))
            pos = find("#", end + 1, stop)
    return tuple(rows)
