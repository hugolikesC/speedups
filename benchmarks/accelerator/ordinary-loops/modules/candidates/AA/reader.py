"""Locate a loaded top-level def by counting newlines in shrinking byte spans.

The caller supplies its physical line, so no earlier def needs to be parsed.
Follow quoted strings, comments and continued lines through the suite. Decline
decorators, inline suites, unusual headers, bare CR and unfamiliar encodings.
The caller must still parse the result and verify the loaded code.
"""

import re


_HEADER = re.compile(rb"def[ \t]+([a-zA-Z_][a-zA-Z_0-9]*)[ \t]*\(")
_SUITE = re.compile(rb"(?:[ \t]*(?:#[^\r\n]*)?\r?\n)+[ \t]+(?=[^ \t\r\n#])")
_MARK = re.compile(rb"#[^\n]*|\\\r?\n|'''|\"\"\"|['\"()\[\]{}:\n\\\f]")
_COOKIE = re.compile(rb"(?m)^[ \t\f]*#[^\r\n]*?coding[:=][ \t]*([-\w.]+)")


def _offset(source, first):
    if first == 1:
        return 0
    lo, hi = 0, len(source)
    need = first - 1
    # Probe near the front for early definitions in large files.
    mid = min(need * 64, (hi + 1) // 2)
    while lo < hi:
        count = source.count(b"\n", lo, mid)
        if count == need:
            return source.rfind(b"\n", lo, mid) + 1
        if count < need:
            lo, need = mid, need - count
        else:
            hi = mid - 1
        mid = (lo + hi + 1) // 2
    return -1


def _after_string(source, pos, quote):
    while True:
        end = source.find(quote, pos)
        if end < 0:
            return -1
        slash = end
        while slash > pos and source[slash - 1] == 92:
            slash -= 1
        if (end - slash) % 2 == 0:
            return end + len(quote)
        pos = end + 1


def extract(source, first, name):
    if first < 1 or first > len(source) or not name.isascii():
        return None
    start = _offset(source, first)
    head = _HEADER.match(source, start) if start >= 0 else None
    if not head or head[1] != name.encode("ascii"):
        return None
    if b"\r" in source and source.count(b"\r") != source.count(b"\r\n"):
        return None
    if source.startswith((b"#", b" ", b"\t", b"\n", b"\r")):
        second = source.find(b"\n", source.find(b"\n") + 1)
        cookie = _COOKIE.search(source, 0, second if second >= 0 else len(source))
        if cookie and cookie[1].lower() not in (b"utf-8", b"utf_8", b"utf8", b"ascii"):
            return None

    # A line supplied inside an ordinary triple-quoted example can also
    # match the header. Decline ambiguous prefixes conservatively.
    if start and (source.count(b'"' * 3, 0, start) % 2 or source.count(b"'" * 3, 0, start) % 2):
        return None
    pos, depth, body = head.end(), 1, False
    while (mark := _MARK.search(source, pos)) is not None:
        token, pos = mark[0], mark.end()
        if token[0] in (34, 39):
            pos = _after_string(source, pos, token)
            if pos < 0:
                return None
            # Reused quotes in an interpolation can hide a continuation.
            begin = mark.start()
            if source[begin-1] in b"fFtT" or source[begin-2:begin].lower() in (b"fr", b"tr"):
                if source.count(b"{", begin, pos) != source.count(b"}", begin, pos):
                    return None
        elif token in (b"(", b"[", b"{"):
            depth += 1
        elif token in (b")", b"]", b"}"):
            depth -= 1
            if depth < 0:
                return None
        elif token == b":" and not depth and not body:
            suite = _SUITE.match(source, pos)
            if not suite:
                return None
            body, pos = True, suite.end()
        elif token == b"\n" and not depth:
            if not body:
                return None
            if pos < len(source) and source[pos] not in b" \t\n\r#":
                return source[start:pos]
        elif token in (b"\\", b"\f"):
            return None
    return source[start:] if body and depth == 0 else None
