"""Scan from the supplied definition line, ignoring dedents in strings,
brackets and continued lines. Decline decorators, inline suites and
formatted strings. The caller must still check the loaded code.
"""

from re import finditer, match

_NEXT = (b"def ", b"@", b"class ", b"async ", b"from ", b"import ", b"if ")


def _line(source, remaining):
    # Count blocks of newlines before locating the last few individually.
    lo, hi = 0, len(source)
    while remaining > 24:
        if hi - lo < remaining:
            return -1
        mid = min((lo + hi) // 2, lo + 64 * remaining)
        count = source.count(b"\n", lo, mid)
        if count >= remaining:
            hi = mid
        else:
            lo, remaining = mid, remaining - count
    for _ in range(remaining):
        lo = source.find(b"\n", lo, hi) + 1
        if not lo:
            return -1
    return lo


def _quoted(source, pos):
    delim = source[pos:pos + 1]
    if source.startswith(delim * 3, pos):
        delim *= 3
    start = pos + len(delim)
    while True:
        end = source.find(delim, start)
        if end < 0:
            return -1
        j = end
        while j > start and source[j - 1] == 92:
            j -= 1
        if (end - j) % 2 == 0:
            return end + len(delim)
        start = end + 1


def extract(source, first, name):
    if first < 1 or not name.isascii() or not name.isidentifier():
        return None
    if b"\f" in source or (b"\r" in source and source.count(b"\r") != source.count(b"\r\n")):
        return None
    start = _line(source, first - 1)
    if start < 0:
        return None
    view = memoryview(source)[start:]
    head = match(rb"def[ \t]+(\w+)[ \t]*\(", view)
    if not head or head[1] != name.encode("ascii"):
        return None

    skip = depth = 0
    header = False
    for hit in finditer(rb"""[()\[\]{}:#'"\\]|\n(?=[^ \t])""", view):
        i = start + hit.start()
        if i < skip:
            continue
        c = source[i]
        if c == 35:
            skip = source.find(b"\n", i)
            if skip < 0:
                break
        elif c in b"'\"":
            if source[i - 1] in b"fFtT" or source[i - 2:i].lower() in (b"fr", b"tr"):
                return None
            skip = _quoted(source, i)
            if skip < 0:
                return None
        elif c == 92:
            if not source.startswith((b"\\\n", b"\\\r\n"), i):
                return None
            skip = source.find(b"\n", i) + 1
        elif c in b"([{":
            depth += 1
        elif c in b")]}":
            depth -= 1
            if depth < 0:
                return None
        elif not depth and c == 58 and not header:
            # Require an indented statement after the header and any blank lines.
            if not match(rb":(?:[ \t]*(?:#[^\n]*)?\r?\n)+[ \t]+[^ \t#\r\n]", view[hit.start():]):
                return None
            header = True
        elif not depth and c == 10:
            if not header:
                return None
            pos = i + 1
            if source.startswith(_NEXT, pos) or source[pos] not in b"#\r\n":
                return source[start:pos]
    return source[start:] if header and depth == 0 else None
