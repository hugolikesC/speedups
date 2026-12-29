"""Scan for line markers from the rare end of each newline pair."""

_HASH = ("\n#", "\n #", "\n  #", "\n   #")
_TICKS = ("\n```", "\n ```", "\n  ```", "\n   ```")
_TILDES = ("\n~~~", "\n ~~~", "\n  ~~~", "\n   ~~~")


def _outside(text):
    """Yield disjoint ranges, skipping even an unterminated final fence."""
    marks = []
    find = text.find
    for token, pairs in (("```", _TICKS), ("~~~", _TILDES)):
        if token[0] not in text:
            continue
        pos = find(token)
        while pos >= 0:
            end = find("\n", pos)
            if end < 0:
                end = len(text)
            if text.endswith(pairs, 0, pos + 3) or (pos < 4 and not text[:pos].strip(" ")):
                marks.append((pos, end))
            pos = find(token, end)

    # Each of the two scans contributed one sorted run.
    marks.sort()
    start = 0
    fence = ""
    for pos, end in marks:
        if fence:
            if text.startswith(fence, pos, end):
                extra = text[pos + len(fence):end].lstrip(fence[0])
                if not extra.strip(" \t"):
                    fence = ""
                    start = end
        else:
            yield start, pos
            line = text[pos:end]
            fence = line[:len(line) - len(line.lstrip(line[0]))]
    if not fence:
        yield start, len(text)


def headings(text):
    if "#" not in text:
        return ()
    rows = []
    find = text.find
    for start, stop in _outside(text):
        pos = find("#", start, stop)
        while pos >= 0:
            end = find("\n", pos)
            if end < 0:
                end = len(text)
            # No second marker on this line can be its first non-space.
            if text.endswith(_HASH, 0, pos + 1) or (pos < 4 and not text[:pos].strip(" ")):
                raw = text[pos + 1:end]
                rest = raw.lstrip("#")
                level = 1 + len(raw) - len(rest)
                if level <= 6 and (not rest or rest[0] in " \t"):
                    title = rest.strip(" \t")
                    if title.endswith("#"):
                        bare = title.rstrip("#")
                        if not bare or bare[-1] in " \t":
                            title = bare.rstrip(" \t")
                    rows.append((level, title))
            pos = find("#", end, stop)
    return tuple(rows)
