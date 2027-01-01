"""Locate a known top-level function by counting LF bytes in blocks.

Shrink the block at the target and find the last few breaks individually.
From that exact line, skip strings and comments and follow continued lines
until the first unindented statement. The caller supplies the source line
and verifies the extracted function. Decline unfamiliar encodings, bare CR,
decorators, inline suites, interpolated strings and ambiguous prefixes.
"""

from re import finditer, match, search


def _offset(source, skip):
    pos = 0
    block = min(32768, 32 * skip)
    while skip > 8:
        end = pos + block
        count = source.count(b"\n", pos, end)
        if count == skip:
            return source.rfind(b"\n", pos, end) + 1
        if count > skip:
            block //= 2
        else:
            if end >= len(source):
                return -1
            pos = end
            skip -= count
            if not count:
                block = min(32768, 2 * block)
    for _ in range(skip):
        pos = source.find(b"\n", pos) + 1
        if not pos:
            return -1
    return pos


# A quoted token ends at its own delimiter. An escape takes both bytes.
_TOKEN = (rb"""#[^\n]*|\\\r?\n|(?s:("{3}|'{3}|["'])(?:\\.|[^\\])*?\1)"""
          rb"""|[()\[\]{}:\n"'\\\f]""")


def extract(source, first, name):
    if not 1 <= first <= len(source) or not name.isascii() or not name.isidentifier():
        return None
    if b"\r" in source and source.count(b"\r") != source.count(b"\r\n"):
        return None
    cookie = match(
        rb"(?:[ \t\f]*(?:#[^\n]*)?\r?\n)?[ \t\f]*#.*?coding[:=][ \t]*([-\w.]+)", source)
    if cookie and cookie[1].lower() not in (b"utf-8", b"utf8", b"utf_8", b"ascii"):
        return None
    start = _offset(source, first - 1)
    if start < 0 or not source.startswith(b"def", start):
        return None
    view = memoryview(source)[start:]
    header = match(rb"def[ \t]+(\w+)[ \t]*\(", view)
    if not header or header[1] != name.encode("ascii"):
        return None

    # Reject a possible continuation or unmatched multiline delimiter.
    # This conservative check does not replace the caller's code comparison.
    if start and (source[max(0, start - 3):start].endswith((b"\\\n", b"\\\r\n"))
                  or source.count(b'"""', 0, start) % 2 or source.count(b"'''", 0, start) % 2):
        return None
    depth = 0
    body = None
    end = len(view)
    for token in finditer(_TOKEN, view):
        at = token.start()
        if token[1]:
            if view[at - 1] in b"fFtT" or (view[at - 1] in b"rR" and view[at - 2] in b"fFtT"):
                return None
            continue
        mark = token[0]
        if mark.startswith(b"#") or mark in (b"\\\n", b"\\\r\n"):
            continue
        if mark in b"([{":
            depth += 1
        elif mark in b")]}":
            depth -= 1
            if depth < 0:
                return None
        elif mark == b":":
            if depth == 0 and body is None:
                if not match(rb"[ \t]*(?:#[^\n]*)?\r?\n", view[at + 1:]):
                    return None
                body = at + 1
        elif mark == b"\n":
            if not depth:
                if body is None:
                    return None
                if at + 1 < end and view[at + 1] not in b" \t#\r\n":
                    end = at + 1
                    break
        else:
            return None
    if depth or body is None or not search(rb"(?m)^[ \t]+[^ \t\r\n#]", view[body:end]):
        return None
    return source[start:start + end]
