def _at_start(text, i):
    if not i or text[i - 1] == "\n":
        return True
    return text[i - 1] == " " and (
        text.endswith(("\n ", "\n  ", "\n   "), 0, i)
        or i <= 3 and not text[:i].strip(" ")
    )


def _resume(text, i, n):
    """Skip an inline triple or the entire block opened here."""
    stop = text.find("\n", i + 3)
    if stop < 0:
        return n
    if not _at_start(text, i):
        return stop + 1
    char = text[i]
    width = 3
    if text[i + 3] == char:
        line = text[i:stop]
        width = len(line) - len(line.lstrip(char))
    fence = text[i:i + width]
    while True:
        i = text.find(fence, stop + 1)
        if i < 0:
            return n
        stop = text.find("\n", i + width)
        if stop < 0:
            return n
        if _at_start(text, i) and (
            stop == i + width or not text[i + width:stop].lstrip(char).strip(" \t")
        ):
            return stop + 1


def headings(text):
    i = text.find("#")
    if i < 0:
        return ()
    rows = []
    n = len(text)
    tick = -1 if "`" in text else n
    wave = -1 if "~" in text else n
    start = 0
    while start < n:
        # Each cursor keeps its next hit until we have passed it.
        if tick < start:
            tick = text.find("```", start)
            if tick < 0:
                tick = n
        if wave < start:
            wave = text.find("~~~", start)
            if wave < 0:
                wave = n
        limit = tick if tick < wave else wave
        while 0 <= i < limit:
            stop = text.find("\n", i + 1)
            if stop < 0:
                stop = n
            if _at_start(text, i):
                j = i + 1
                while j < stop and text[j] == "#" and j - i < 6:
                    j += 1
                if j == stop or text[j] in " \t":
                    title = text[j + 1:stop].strip(" \t")
                    if title and title[-1] == "#":
                        bare = title.rstrip("#")
                        if not bare or bare[-1] in " \t":
                            title = bare.rstrip(" \t")
                    rows.append((j - i, title))
            i = text.find("#", stop + 1)
        if i < 0:
            break
        start = _resume(text, limit, n)
        if i < start:
            i = text.find("#", start)
    return tuple(rows)
