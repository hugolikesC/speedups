"""Extract one plain top-level function from trusted UTF-8 or ASCII bytes.

Bound the partial line split, then scan for an unindented logical line.
Decline ambiguous strings. The caller must verify the parsed code.
"""


def _line(source, first):
    if first == 1:
        return 0
    left, right = 0, len(source)
    needed = first - 1
    # Bound the first probe for targets near the start of a large file.
    probe = max(512, needed * 32)
    while right - left > 512:
        mid = min(left + probe, (left + right) // 2)
        seen = source.count(b"\n", left, mid)
        if seen >= needed:
            right = mid
        else:
            left = mid
            needed -= seen
            probe *= 2
    pieces = source[left:right].split(b"\n", needed)
    return right - len(pieces[-1]) if len(pieces) > needed else -1


def _quoted_end(source, pos):
    if source[pos-1] in b"fFtT" or source[pos-2:pos].lower() in (b"fr", b"tr"):
        return -1
    mark = source[pos:pos+1]
    mark = mark * 3 if source.startswith(mark * 3, pos) else mark
    pos += len(mark)
    while True:
        end = source.find(mark, pos)
        if end < 0:
            return -1
        back = end
        while source[back-1] == 92:
            back -= 1
        if (end - back) % 2 == 0:
            return end + len(mark)
        pos = end + 1


def extract(source, first, name):
    if not 1 <= first <= len(source) or not name.isascii() or not name.isidentifier():
        return None
    start = _line(source, first)
    if start < 0 or not source.startswith((b"def ", b"def\t"), start):
        return None
    eol = source.find(b"\n", start)
    pos = source.find(b"(", start, eol if eol >= 0 else len(source))
    if pos < 0 or source[start:pos].split(None, 2) != [b"def", name.encode("ascii")]:
        return None

    # A new def or class cannot be in brackets. Rule out spanning strings.
    size, edge = len(source), pos
    while edge:
        edge = source.find(b"\n", edge) + 1
        if edge == size or source[edge] not in b" \t\n#\r":
            break
    if edge and source.startswith((b"def ", b"class ", b"async def "), edge):
        part = source[start:edge]
        if (source.find(13, 0, edge) < 0 and 92 not in part
                and b'"' * 3 not in part and b"'" * 3 not in part):
            return part

    depth = 0
    while pos < size:
        ch = source[pos]
        if ch == 10:
            if not depth and pos + 1 < size and source[pos+1] not in b" \t\n#\r":
                break
        elif ch == 35:  # comment
            pos = source.find(b"\n", pos)
            if pos < 0:
                pos = size
            continue
        elif ch in b"'\x22":
            pos = _quoted_end(source, pos)
            if pos < 0:
                return None
            continue
        elif ch in b"([{":
            depth += 1
        elif ch in b")]}":
            depth -= 1
            if depth < 0:
                return None
        elif ch == 92:  # explicit continuation
            pos += 2 if source.startswith(b"\r", pos + 1) else 1
            if not source.startswith(b"\n", pos):
                return None
        pos += 1
    if depth or (source.find(13, 0, pos+1) >= 0 and
                 source.count(b"\r", 0, pos+1) != source.count(b"\r\n", 0, pos+1)):
        return None
    return source[start:pos+1]
