"""Find a UTF-8 def by newline counts, then stop at a logical dedent.
Skip comments and quoted text. Decline inline suites, leading decorators
and complex interpolation. The caller must still parse and verify the code.
"""

_QUOTES = bytes.maketrans(b"'\"#", bytes(3))
_BRACKETS = bytes.maketrans(b"[]{}", b"()()")


def _start(data, skip):
    lo, hi = 0, len(data)
    while skip > 32 and hi - lo > 256:
        mid = (lo + hi) // 2
        found = data.count(b"\n", lo, mid)
        if found >= skip:
            hi = mid
        else:
            lo, skip = mid, skip - found
    for _ in range(skip):
        lo = data.index(b"\n", lo, hi) + 1
    return lo


def _quoted(data, pos):
    if data[max(0, pos - 2):pos].lower().endswith((b"f", b"fr", b"t", b"tr")):
        raise ValueError
    token = data[pos:pos + 1]
    if data.startswith(token * 3, pos):
        token *= 3
    pos += len(token)
    while True:
        end = back = data.index(token, pos)
        while data[back - 1] == 92:
            back -= 1
        if (end - back) % 2 == 0:
            return end + len(token)
        pos = end + 1


def _outside(data, start):
    # A wrong line can point inside a string spanning multiple lines.
    if not (data.endswith((b"\\\n", b"\\\r\n"), 0, start)
            or data.find(b'"""', 0, start) >= 0 or data.find(b"'''", 0, start) >= 0):
        return True
    marks = data[:start].translate(_QUOTES)
    pos = 0
    while (i := marks.find(b"\0", pos)) >= 0:
        pos = data.index(b"\n", i) + 1 if data[i] == 35 else _quoted(data, i)
    return pos <= start


def _line(data, pos):
    parts = []
    while True:
        newline = data.find(b"\n", pos)
        end = len(data) if newline < 0 else newline
        base, marks = pos, data[pos:end].translate(_QUOTES)
        while (at := marks.find(b"\0", pos - base)) >= 0:
            at += base
            parts.append(data[pos:at])
            if data[at] == 35:
                return b"".join(parts), end + 1
            parts.append(b"S")
            pos = _quoted(data, at)
        if pos <= end:
            parts.append(data[pos:end])
            return b"".join(parts), end + 1


def extract(source, first, name):
    if first < 1 or not name.isidentifier():
        return None
    if b"\r" in source and source.count(b"\r") != source.count(b"\r\n"):
        return None
    try:
        pos = start = _start(source, first - 1)
        if not source.startswith((b"def ", b"def\t"), start) or not _outside(source, start):
            return None
        depth, header, body, continued = 0, True, False, False
        while pos < len(source):
            if not (header or depth or continued) and source[pos] not in b" \t\r\n#":
                break
            line, after = _line(source, pos)
            if pos == start and line[3:].partition(b"(")[0].strip() != name.encode("ascii"):
                return None
            pos, code = after, line.rstrip().translate(_BRACKETS)
            continued = code.endswith(b"\\")
            depth += code.count(b"(") - code.count(b")")
            if header and not (depth or continued):
                if not code.endswith(b":"):
                    return None
                header = False
            elif not header and code:
                body = True
        if body and not depth and not continued:
            return source[start:pos]
    except ValueError:
        return None
