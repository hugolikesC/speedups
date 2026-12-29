def _next(text, triple, start):
    hit = text.find(triple, start)
    return len(text) if hit < 0 else hit


def headings(text):
    find = text.find
    sharp = find("#")
    if sharp < 0:
        return ()

    # A single-character check can rule out a whole family of fences.
    size = len(text)
    tick = _next(text, "```", 0) if "`" in text else size
    wave = _next(text, "~~~", 0) if "~" in text else size
    boundary = min(tick, wave)
    rows = []
    fence = ""

    while sharp >= 0:
        start = sharp if sharp < boundary else boundary
        end = find("\n", start)
        if end < 0:
            end = size

        # A line can have only one marker. Advance every hit on that line.
        if sharp < end:
            sharp = find("#", end + 1)
        if boundary < end and sharp >= 0:
            if tick < end:
                tick = _next(text, "```", end + 1)
            if wave < end:
                wave = _next(text, "~~~", end + 1)
            boundary = min(tick, wave)

        if start and text[start - 1] != "\n":
            if text[start - 1] != " ":
                continue
            # Four preceding characters suffice to reject excess indentation.
            prefix = text[max(0, start - 4):start].rpartition("\n")[2]
            if prefix not in (" ", "  ", "   "):
                continue

        if text[start] != "#":
            line = text[start:end]
            if fence:
                if line.startswith(fence) and not line.lstrip(fence[0]).strip(" \t"):
                    fence = ""
            else:
                width = len(line) - len(line.lstrip(line[0]))
                fence = line[:width]
            continue
        if fence:
            continue

        pos = start + 1
        while pos < end and pos - start < 6 and text[pos] == "#":
            pos += 1
        if pos < end and text[pos] not in " \t":
            continue
        # Skip the first separator. An empty heading still slices to "".
        title = text[pos + 1:end].strip(" \t")
        if title.endswith("#"):
            bare = title.rstrip("#")
            if not bare or bare[-1] in " \t":
                title = bare.rstrip(" \t")
        rows.append((pos - start, title))

    return tuple(rows)
