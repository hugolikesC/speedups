"""Extract an ASCII def at a known physical line, without parsing its module.

Use counted spans to locate the line. A regular expression takes an indented
suite through EOF or the next unambiguous definition. For other boundaries,
track bracket depth and skip comments, strings and escaped newlines. Decline
unusual encodings, inline suites, form feeds and uncertain formatted strings.
The caller still needs to parse the slice and verify the entire code object.
"""
import re

_HEADER = re.compile(rb"def[ \t]+([a-zA-Z_]\w*)[ \t]*\(")
_COOKIE = re.compile(rb"(?:[ \t]*(?:#[^\r\n]*)?\r?\n)??[ \t]*#[^\n]*?coding[:=][ \t]*([-\w.]+)")
_BODY = rb"(?:[ \t]*(?:#[^\r\n]*)?\r?\n)+[ \t]+(?=[^ \t#\r\n])"
_INDENT = re.compile(_BODY)
_BLOCK = re.compile(rb"[^#\n]*\)[ \t]*(?:->[^:#\n]*)?:" + _BODY +
                    rb"[^\n]*(?:\n(?:[ \t#][^\n]*|\r?(?=\n)))*\n?")
_FIELDS = re.compile(rb"""(?:[^{}\\]|\{\{|\}\}|\{[^{}'"\\#\n]*\})*""")
_SHIELD = (rb"""#[^\n]*|(?P<fmt>[fFtT][rR]?)?(?P<q>'{3}|"{3}|'|")"""
           rb"""(?:[^'"\\]+|\\.|(?!(?P=q))['"])*(?P<end>(?P=q))?""")
_PREFIX = re.compile(_SHIELD, re.S)
_TOKEN = re.compile(_SHIELD + rb"|\\\r?\n|[(){}\[\]:]|\n(?=[^ \t#\r\n])", re.S)


def _offset(source, count):
    lo, hi = 0, len(source)
    while count > 16 and hi - lo > 64:
        mid = (lo + hi) // 2
        lines = source.count(b"\n", lo, mid)
        if lines < count:
            lo, count = mid, count - lines
        else:
            hi = mid
    for _ in range(count):
        lo = source.find(b"\n", lo, hi) + 1
        if not lo:
            return -1
    return lo


def _uncertain(t):
    return t.lastgroup == "q" or (t.start("fmt") >= 0 and
        not _FIELDS.fullmatch(t.string, t.end("q"), t.start("end")))


def _closed(source, lo, hi):
    if source.endswith((b"\\\n", b"\\\r\n"), lo, hi):
        return False
    # Only a long string or a line continuation can hide a column-zero def.
    last = max(source.rfind(b"'''", lo, hi), source.rfind(b'"""', lo, hi))
    if last >= 0:
        for token in _PREFIX.finditer(source, lo, hi):
            if _uncertain(token):
                return False
            if token.end() > last:
                break
    return True


def extract(source, first, name):
    if first < 1 or not name.isascii() or not source.isascii() or b"\f" in source:
        return None
    if b"\r" in source and source.count(b"\r") != source.count(b"\r\n"):
        return None
    cookie = _COOKIE.match(source)
    if cookie and cookie[1].lower() not in (b"ascii", b"utf-8", b"utf8"):
        return None
    start = _offset(source, first - 1)
    if start < 0:
        return None
    head = _HEADER.match(source, start)
    if not head or head[1] != name.encode("ascii"):
        return None
    if not _closed(source, 0, start):
        return None
    block = _BLOCK.match(source, head.end())
    if block:
        end = block.end()
        if end == len(source) or (
            source.startswith((b"def ", b"class ", b"async def "), end)
            and _closed(source, start, end)
        ):
            return source[start:end]

    depth, suite = 1, False
    for token in _TOKEN.finditer(source, head.end()):
        if _uncertain(token):
            return None
        char = source[token.start()]
        if char in b"([{":
            depth += 1
        elif char in b")]}":
            depth -= 1
        elif not depth and char == ord(":") and not suite:
            if not _INDENT.match(source, token.end()):
                return None
            suite = True
        elif not depth and char == ord("\n"):
            return source[start:token.end()] if suite else None
    return source[start:] if suite and not depth else None
