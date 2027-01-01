"""Find a def by counting newlines over shrinking spans without a line array.
Skip quoted strings and bracketed continuations in a linear scan. Decline
bare CR, unusual encodings and headers, complex formatted strings, and
excerpts above LIMIT. The caller must still parse and compare all code.
"""

import re

LIMIT = 64 * 1024
_HEAD = re.compile(rb'def[ \t]+([A-Za-z_]\w{0,255})[ \t]*\(')
_COOKIE = re.compile(rb'(?i)(?:[^\n]*\n)?[ \t\f]*#[^\n]*coding[:=][ \t]*(?!utf[-_]?8\b|ascii\b)[\w.-]')
_PREFIX = re.compile(rb"""['"#]""")
_COMPLEX = re.compile(rb"""['"#\\]|{{|}}""")
_EVENT = re.compile(rb"""[][(){}'"#\\\f]|\n(?=[^ \t#\r\n\f])""")


def _line(s, skip):
    lo, hi = 0, len(s)
    while skip > 8 and hi - lo > 128:
        # Probe near the front for early definitions, doubling on long lines.
        mid = lo + min((hi - lo) // 2, max(lo, 64 * skip))
        found = s.count(b'\n', lo, mid)
        if found >= skip:
            hi = mid
        else:
            lo, skip = mid, skip - found
    for _ in range(skip):
        lo = s.find(b'\n', lo, hi) + 1
        if not lo:
            return -1
    return lo


def _literal(s, p, end):
    fmt = s[max(p - 2, 0):p].lower().endswith((b'f', b'fr', b't', b'tr'))
    mark = s[p:p + 1]
    if s.startswith(mark * 3, p, end):
        mark *= 3
    p += len(mark)
    while (q := s.find(mark, p, end)) >= 0:
        if fmt and (_COMPLEX.search(s, p, q) or s.count(b'{', p, q) != s.count(b'}', p, q)):
            return -1
        j = q
        while s[j - 1] == 92:
            j -= 1
        if (q - j) % 2 == 0:
            return q + len(mark)
        p = q + 1  # An escaped quote can precede the real triple delimiter.
    return -1


def extract(source, first, name):
    if not 1 <= first <= len(source) + 1 or not name.isascii() or len(name) > 256:
        return None
    start = _line(source, first - 1)
    end = min(len(source), start + LIMIT)
    head = _HEAD.match(source, start, end) if start >= 0 else None
    if not head or head.group(1) != name.encode('ascii'):
        return None
    if _COOKIE.match(source) or source.endswith((b'\\\n', b'\\\r\n'), 0, start):
        return None
    if b'\r' in source and source.count(b'\r') != source.count(b'\r\n'):
        return None

    # A convincing header can be part of a multiline string on a wrong line.
    if source.find(b'"""', 0, start) >= 0 or source.find(b"'''", 0, start) >= 0:
        i = 0
        while m := _PREFIX.search(source, i, start):
            p = m.start()
            i = source.find(b'\n', p, start) if source[p] == 35 else _literal(source, p, start)
            if i < 0:
                return None

    i, depth = head.end(), 1
    while m := _EVENT.search(source, i, end):
        p, i = m.span()
        c = source[p]
        if c == 10:
            if not depth:
                return source[start:i]
        elif c in b'([{':
            depth += 1
        elif c in b')]}':
            depth -= 1
            if depth < 0:
                return None
        elif c == 35:
            i = source.find(b'\n', p, end)
            if i < 0:
                break
        elif c in (34, 39):
            i = _literal(source, p, end)
            if i < 0:
                return None
        elif c == 92 and source.startswith((b'\n', b'\r\n'), i, end):
            i += 1 + (source[i] == 13)
        else:
            return None
    return source[start:] if end == len(source) and not depth else None
