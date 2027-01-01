"""Slice one ordinary def at its known physical line in trusted Python.

Locate the requested line by counting newlines in blocks. Scan from there.
A flush-left statement ends the suite only outside strings and continued
lines. Decline decorated starts, unusual headers, complex interpolation
and bare CR. The caller still has to parse and verify the resulting excerpt.
"""


def _start(data, skip):
    lo, hi = 0, len(data)
    while skip > 12 and hi - lo > 256:
        mid = min((lo + hi) // 2, lo + max(4096, 64 * skip))
        count = data.count(b"\n", lo, mid)
        if count >= skip:
            hi = mid
        else:
            lo = mid
            skip -= count
    for _ in range(skip):
        lo = data.find(b"\n", lo, hi) + 1
        if not lo:
            return None
    return lo


def _after_string(data, pos):
    formatted = data[pos - 1] in b"fFtT" or data[pos - 2:pos].lower() in (b"fr", b"tr")
    mark = data[pos:pos + 1]
    if data.startswith(mark * 3, pos):
        mark *= 3
    pos += len(mark)
    begin = pos
    while True:
        end = data.find(mark, pos)
        if end < 0:
            return None
        back = end
        while back > pos and data[back - 1] == 92:
            back -= 1
        if (end - back) % 2 == 0:
            if formatted:  # A nested expression can reuse the outer quotes.
                part = data[begin:end]
                if part.count(b"{") != part.count(b"}") or any(
                        x in part for x in (b"{{", b"}}", b"#", b"\\", b"'", b'"')):
                    return None
            return end + len(mark)
        pos = end + 1  # A triple delimiter can overlap an escaped quote.


def extract(source, first, name):
    if first < 1 or not name.isascii() or not name.isidentifier():
        return None
    start = _start(source, first - 1)
    if start is None or not source.startswith(b"def", start):
        return None
    if b"\r" in source and source.count(b"\r") != source.count(b"\r\n"):
        return None
    end = source.find(b"\n", start)
    size = len(source)
    opening = source.find(b"(", start, size if end < 0 else end)
    if opening < 0 or source[start:opening].split() != [b"def", name.encode()]:
        return None

    i, depth = opening + 1, 1
    while i < size:
        char = source[i]
        if char == 10 and not depth:
            i += 1
            line = i
            while i < size and source[i] in b" \t\f":
                i += 1
            # Form feed resets indentation, even after spaces or tabs.
            if i < size and source[i] not in b"#\r\n" and (i == line or source[i - 1] == 12):
                return source[start:line]
            continue
        if char == 35:
            i = source.find(b"\n", i)
            if i < 0:
                break
            continue
        if char in b"'\"":
            i = _after_string(source, i)
            if i is None:
                return None
            continue
        if char in b"([{":
            depth += 1
        elif char in b")]}":
            depth -= 1
            if depth < 0:
                return None
        elif char == 92:
            if not source.startswith((b"\\\n", b"\\\r\n"), i):
                return None
            i += 2 if source[i + 1] == 10 else 3
            continue
        i += 1
    return None if depth else source[start:]
