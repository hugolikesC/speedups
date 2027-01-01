"""Locate a plain def by counting lines between matching header prefixes.

Check for multiline text around the requested line, then stop at the next
statement in column zero outside brackets, strings and continuations.
Decline ambiguous quote prefixes, encoding cookies and unusual spacing
around the name. The caller must still parse the excerpt and verify loaded code.
"""

from re import finditer


def _visible(s, stop):
    continued = (b"\\\n", b"\\\r\n")
    # Advance both quote searches past each complete multiline string.
    a = s.find(b"'''", 0, stop)
    b = s.find(b'"""', 0, stop)
    while a >= 0 or b >= 0:
        i = a if b < 0 or 0 <= a < b else b
        line = s.rfind(b"\n", 0, i) + 1
        if s.endswith(continued, 0, line):
            return False
        lead = s[line:i]
        if b"#" in lead or b"'" in lead or b'"' in lead:
            return False
        j = s.find(s[i:i + 3], i + 3, stop)
        if j < 0 or s[j - 1] == 92:
            return False
        if 0 <= a < j + 3:
            a = s.find(b"'''", j + 3, stop)
        if 0 <= b < j + 3:
            b = s.find(b'"""', j + 3, stop)
    return not s.endswith(continued, 0, stop)


def _block(s, start):
    depth = skip = 0
    for event in finditer(rb"""[\n#'"\\(){}\[\]]""", memoryview(s)[start:]):
        i = start + event.start()
        if i < skip:
            continue
        c = s[i]
        if c == 10:
            if not depth and i + 1 < len(s) and s[i + 1] not in b" \t\r\n#":
                return s[start:i + 1]
        elif c == 35:
            skip = s.find(b"\n", i)
            if skip < 0:
                break
        elif c in (34, 39):
            mark = s[i:i + 1]
            if s.startswith(mark * 3, i):
                mark *= 3
            skip = i + len(mark)
            while True:
                end = s.find(mark, skip)
                if end < 0:
                    return None
                k = end
                while s[k - 1] == 92:
                    k -= 1
                if (end - k) % 2 == 0:
                    skip = end + len(mark)
                    break
                skip = end + 1
        elif c == 92:
            skip = i + (3 if s.startswith(b"\\\r\n", i) else 2)
        elif c in b"([{":
            depth += 1
        else:
            depth -= 1
            if depth < 0:
                return None
    return None if depth else s[start:]


def extract(source, first, name):
    if first < 1 or not name.isascii() or not name.isidentifier() or b"\f" in source:
        return None
    if b"\r" in source and source.count(b"\r") != source.count(b"\r\n"):
        return None
    head = b"def " + name.encode("ascii") + b"("
    needle = b"\n" + head
    start, line = 0, 1
    while line < first:
        found = source.find(needle, start)
        if found < 0:
            return None
        line += source.count(b"\n", start, found + 1)
        start = found + 1
    if line != first or not source.startswith(head, start):
        return None
    if not _visible(source, start):
        return None
    end = source.find(b"\n", source.find(b"\n") + 1)
    front = source[:end] if end >= 0 else source
    if b"#" in front and (b"coding:" in front or b"coding=" in front):
        return None
    return _block(source, start)
