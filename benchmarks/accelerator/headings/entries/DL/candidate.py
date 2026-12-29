"""Find Markdown headings by walking three marker positions."""


def _margin(text, pos):
    return (pos == 0 or text[pos - 1] == "\n" or
            text[pos - 1] == " " and (
                text.endswith(("\n ", "\n  ", "\n   "), 0, pos) or
                pos <= 3 and text[:pos] == " " * pos))


def _next(text, triple, start):
    pos = text.find(triple, start)
    return len(text) if pos < 0 else pos


def _skip(text, pos):
    # An inline triple can only invalidate its own line.
    end = text.find("\n", pos + 3)
    if end < 0 or not _margin(text, pos):
        return end

    char = text[pos]
    stop = pos + 3
    if text[stop] == char:
        stop = end - len(text[stop:end].lstrip(char))
    run = text[pos:stop]
    while True:
        pos = text.find(run, end + 1)
        if pos < 0:
            return -1
        stop = pos + len(run)
        end = text.find("\n", stop)
        if end < 0:
            return -1
        if _margin(text, pos) and (
                stop == end or not text[stop:end].lstrip(char).strip(" \t")):
            return end


def headings(text):
    find = text.find
    pos = find("#")
    if pos < 0:
        return ()
    n = len(text)
    ticks = _next(text, "```", 0) if "`" in text else n
    waves = _next(text, "~~~", 0) if "~" in text else n
    rows = []
    while pos >= 0:
        if ticks < pos or waves < pos:
            end = _skip(text, min(ticks, waves))
            if end < 0:
                break
            # Retain each search result until its line has been consumed.
            if pos < end:
                pos = find("#", end + 1)
                if pos < 0:
                    break
            if ticks < end:
                ticks = _next(text, "```", end + 1)
            if waves < end:
                waves = _next(text, "~~~", end + 1)
            continue

        end = find("\n", pos + 1)
        if end < 0:
            end = n
        if not pos or text[pos - 1] == "\n" or (
                text[pos - 1] == " " and _margin(text, pos)):
            stop = pos + 1
            while stop < end and text[stop] == "#" and stop - pos < 6:
                stop += 1
            if stop == end or text[stop] in " \t":
                title = text[stop + 1:end].strip(" \t")
                if title and title[-1] == "#":
                    bare = title.rstrip("#")
                    if not bare or bare[-1] in " \t":
                        title = bare.rstrip(" \t")
                rows.append((stop - pos, title))
        pos = find("#", end + 1)
    return tuple(rows)
