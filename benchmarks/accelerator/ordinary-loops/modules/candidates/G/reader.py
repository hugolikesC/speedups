"""Find a def by name and line, then scan to the next top-level statement.
Decline ambiguous quotes, unfamiliar encodings, formatted strings, explicit
continuations and single-line suites. The caller still checks the code.
"""

from re import finditer, match

_FORMATS = (b"f", b"fr", b"t", b"tr")


def _outside_string(source, stop):
    # Jump from one triple-quoted string to its end. A delimiter inside
    # a comment or another literal on the same line is ambiguous here.
    single = source.find(b"'''", 0, stop)
    double = source.find(b'"""', 0, stop)
    while single >= 0 or double >= 0:
        i = double if single < 0 or 0 <= double < single else single
        prefix = source[source.rfind(b"\n", 0, i) + 1:i]
        if (b"#" in prefix or b"'" in prefix or b'"' in prefix
                or prefix.lower().endswith(_FORMATS)):
            return False
        end = source.find(source[i:i + 3], i + 3, stop)
        if end < 0 or source[end - 1] == 92:
            return False
        if 0 <= single < end + 3:
            single = source.find(b"'''", end + 3, stop)
        if 0 <= double < end + 3:
            double = source.find(b'"""', end + 3, stop)
    return not source[max(0, stop - 3):stop].endswith((b"\\\n", b"\\\r\n"))


# Match a complete literal, including escaped characters, before considering
# any newline, bracket or comment inside it.
_EVENTS = (
    rb"""#[^\n]*|(?P<q>'{3}|"{3}|['"])(?:\\[\s\S]|(?!(?P=q))[^\\])*(?P=q)"""
    rb"""|[()\[\]{}:\n\f\\'"]"""
)


def extract(source, first, name):
    if first < 1 or not name.isascii() or not name.isidentifier():
        return None
    marker = b"def " + name.encode("ascii")
    cursor, line = 0, 1
    while True:
        start = source.find(marker, cursor)
        if start < 0:
            return None
        line += source.count(b"\n", cursor, start)
        cursor = start + len(marker)
        if line >= first:
            break
    if line != first or (start and source[start - 1] != 10):
        return None
    while source[cursor:cursor + 1] in (b" ", b"\t"):
        cursor += 1
    if source[cursor:cursor + 1] != b"(":
        return None
    codec = match(rb"(?:[^\n]*\n)?[ \t\f]*#[^\n]*?coding[:=][ \t]*([-\w.]+)", source)
    if codec and codec[1].lower() not in (b"utf8", b"utf-8", b"ascii"):
        return None
    if b"\r" in source and source.count(b"\r") != source.count(b"\r\n"):
        return None
    if not _outside_string(source, start):
        return None

    depth, header, body = 0, True, False
    stop = len(source)
    for event in finditer(_EVENTS, memoryview(source)[cursor:]):
        i = cursor + event.start()
        ch = source[i]
        if ch in b"([{":
            depth += 1
        elif ch in b")]}":
            depth -= 1
            if depth < 0:
                return None
        elif ch in b"'\"":
            if event.end() - event.start() == 1 or source[i - 2:i].lower().endswith(_FORMATS):
                return None
        elif ch in b"\\\f":
            return None
        elif ch == 58 and header and depth == 0:
            end = source.find(b"\n", i)
            if end < 0 or source[i + 1:end].partition(b"#")[0].strip():
                return None
            header = False
        elif ch == 10 and depth == 0:
            j = i + 1
            if header:
                return None
            if j < stop and source[j] not in b" \t\r\n#":
                return source[start:j] if body else None
            if not body:
                while j < stop and source[j] in b" \t":
                    j += 1
                body = j < stop and source[j] not in b"\r\n#"
    return source[start:stop] if body and depth == 0 else None
