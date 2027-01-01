"""Locate one ordinary top-level def by name and exact source line.

Partition on the def marker and count LF bytes in bulk. Scan only the
selected block for logical line ends, skipping strings and comments.
Decline unusual headers, ambiguous quote boundaries and interpolated
strings. The caller still checks syntax and the loaded code object.
"""

import re


# Match comments, explicit joins, whole literals and structural characters.
# The two alternatives inside a literal cannot consume the same byte.
_TOKENS = (
    rb'#[^\n]*|\\\r?\n|'
    rb'("""|\'\'\'|"|\')(?:\\[\s\S]|(?!\1)[^\\])*\1|'
    rb"""[\n()\[\]{}:'"\\]"""
)


def _start(source, first, mark):
    if first == 1:
        return 0 if source.startswith(mark) else None
    head, sep, _ = source.partition(b"\n" + mark)
    if not sep:
        return None
    line = head.count(b"\n") + 2
    start = len(head) + 1
    # A longer identifier or an earlier definition can share the marker.
    while line < first:
        at = source.find(sep, start)
        if at < 0:
            return None
        line += source.count(b"\n", start, at + 1)
        start = at + 1
    if line != first:
        return None
    if source.count(b'"""', 0, start) % 2 or source.count(b"'''", 0, start) % 2:
        return None
    return start


def extract(source, first, name):
    if first < 1 or not name.isascii() or not name.isidentifier():
        return None
    if b"\f" in source or source.startswith(b"\xef\xbb\xbf"):
        return None
    if b"\r" in source and source.count(b"\r\n") != source.count(b"\r"):
        return None
    second = source.find(b"\n", source.find(b"\n") + 1)
    if source.find(b"coding", 0, second) >= 0:
        cookie = re.search(rb"(?m)^[ \t]*#[^\n]*coding[:=][ \t]*([-\w.]+)", source[:second])
        if cookie and cookie[1].lower() not in (b"utf-8", b"utf8", b"ascii"):
            return None
    mark = b"def " + name.encode("ascii")
    start = _start(source, first, mark + b"(")
    if start is None:
        start = _start(source, first, mark)
        if start is None:
            return None
    pos = start + len(mark)
    while pos < len(source) and source[pos] in b" \t":
        pos += 1
    if not source.startswith(b"(", pos):
        return None

    depth = 0
    colon = body = None
    end = len(source)
    for match in re.finditer(_TOKENS, memoryview(source)[pos:]):
        i = pos + match.start()
        ch = source[i:i + 1]
        if ch in b"([{":
            depth += 1
        elif ch in b")]}":
            depth -= 1
            if depth < 0:
                return None
        elif ch in b"'\"":
            if match.end() == match.start() + 1:
                return None
            if source[i - 2:i].lower().endswith((b"f", b"fr", b"t", b"tr")):
                return None
        elif ch == b"\\" and match.end() == match.start() + 1:
            return None
        elif ch == b":" and not depth and body is None:
            colon = i
        elif ch == b"\n" and not depth:
            if body is None:
                if colon is None or source[colon + 1:i].partition(b"#")[0].strip():
                    return None
                body = i + 1
            if i + 1 < end and source[i + 1] not in b" \t\r\n#":
                end = i + 1
                break
    if depth or body is None or body >= end:
        return None
    return source[start:end]
