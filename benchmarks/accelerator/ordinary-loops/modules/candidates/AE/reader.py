"""Extract a top-level def at a trusted physical line in ASCII or UTF-8 source.

Search forward for newlines followed by a possible statement in column zero.
Ignore candidates in strings, bracketed expressions and continued lines. Reject
decorator lines, unusual headers, form feeds and ambiguous interpolated strings.
The caller still checks the syntax, identity and loaded code of the excerpt.
"""

from re import finditer, match, search


_HEADER = rb"def[ \t]+([A-Za-z_]\w*)[ \t]*\("
_EVENT = rb"""\n(?=[^ \t\r\n\f#])|[\\#'"\f:()\[\]{}]"""


def _line_start(source, first):
    # Count newlines in progressively smaller spans without splitting the file.
    lo, hi = 0, len(source)
    left = first - 1
    if not 0 <= left <= hi:
        return None
    while left > 12 and hi - lo > 32:
        mid = (lo + hi) // 2
        found = source.count(b"\n", lo, mid)
        if found == left:
            return source.rfind(b"\n", lo, mid) + 1
        if found > left:
            hi = mid
        else:
            lo = mid
            left -= found
    for _ in range(left):
        lo = source.find(b"\n", lo, hi) + 1
        if not lo:
            return None
    return lo


def _after_string(source, start):
    mark = source[start:start + 1]
    if source.startswith(mark * 3, start):
        mark *= 3
    pos = start + len(mark)
    while True:
        end = source.find(mark, pos)
        if end < 0:
            return None
        back = end
        while back > pos and source[back - 1] == ord("\\"):
            back -= 1
        if (end - back) % 2 == 0:
            return end + len(mark)
        pos = end + 1


def extract(source, first, name):
    if not name.isascii() or (b"\r" in source and search(rb"\r(?!\n)", source)):
        return None
    start = _line_start(source, first)
    if start is None:
        return None
    view = memoryview(source)[start:]
    header = match(_HEADER, view)
    if not header or header[1] != name.encode("ascii"):
        return None
    depth = 1
    colon = False
    base = resume = start + header.end()
    for event in finditer(_EVENT, view[header.end():]):
        pos = base + event.start()
        if pos < resume:
            continue
        char = event[0]
        if char == b"\n":
            if depth == 0:
                return source[start:pos + 1] if colon else None
        elif char == b"#":
            resume = source.find(b"\n", pos)
            if resume < 0:
                break
        elif char in b"'\"":
            if source[pos - 2:pos].lower().endswith((b"f", b"fr", b"t", b"tr")):
                return None
            resume = _after_string(source, pos)
            if resume is None:
                return None
        elif char in b"([{":
            depth += 1
        elif char in b")]}":
            depth -= 1
            if depth < 0:
                return None
        elif char == b":":
            colon = colon or depth == 0
        elif char == b"\\" and source.startswith((b"\\\n", b"\\\r\n"), pos):
            resume = pos + 2 + (source[pos + 1] == ord("\r"))
        else:
            return None
    return source[start:] if colon and not depth else None
