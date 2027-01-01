"""Extract an ordinary top-level def from trusted Python source.

Anchor the header to the requested line. Scan logical lines through the
suite, skipping strings, comments and continued expressions before testing
indentation. Decline bare CR, form feeds, decorators on the requested line
and interpolated strings with potentially nested syntax. The caller still
has to parse the result and compare the loaded code.
"""

import re


def _after_string(data, start):
    prefix = data[max(0, start - 2):start].lower()
    formatted = prefix.endswith((b"f", b"fr", b"t", b"tr"))
    mark = data[start:start + 1]
    if data.startswith(mark * 3, start):
        mark *= 3
    pos = start + len(mark)
    while True:
        close = data.find(mark, pos)
        if close < 0:
            return None
        back = close
        while back > pos and data[back - 1] == 92:
            back -= 1
        if (close - back) % 2 == 0:
            # A matching quote inside a replacement field can be ambiguous.
            if formatted and data.count(b"{", start, close) != data.count(b"}", start, close):
                return None
            return close + len(mark)
        pos = close + 1


def _inside_string(source, offset):
    # An apparent definition can occur on its own line inside a docstring.
    if source.find(b'"""', 0, offset) < 0 and source.find(b"'''", 0, offset) < 0:
        return False
    end = 0
    for match in re.finditer(rb"""['"#]""", source[:offset]):
        i = match.start()
        if i < end:
            continue
        if source[i] == 35:
            end = source.find(b"\n", i)
        else:
            end = _after_string(source, i)
            if end is None or end > offset:
                return True
    return False


def extract(source, first, name):
    if not 1 <= first <= len(source) or not name.isascii():
        return None
    if b"\f" in source or (b"\r" in source and source.count(b"\r") != source.count(b"\r\n")):
        return None
    lines = source.split(b"\n", first - 1)
    if len(lines) != first:
        return None
    data = lines.pop()
    header = re.match(rb"def[ \t]+([A-Za-z_]\w*)[ \t]*\(", data)
    if not header or header[1] != name.encode("ascii"):
        return None
    if first > 1 and (lines[-1].rstrip(b"\r").endswith(b"\\") or
                      _inside_string(source, len(source) - len(data))):
        return None

    del lines
    depth = pos = 0
    body = False
    while pos < len(data):
        char = data[pos]
        if char in b"'\"":
            pos = _after_string(data, pos)
            if pos is None:
                return None
            continue
        if char == 35:
            pos = data.find(b"\n", pos)
            if pos < 0:
                break
            continue
        if char == 92:
            pos += 3 if data.startswith(b"\\\r\n", pos) else 2
            continue
        if char in b"([{":
            depth += 1
        elif char in b")]}":
            depth -= 1
        elif char == 10 and depth == 0:
            following = data[pos + 1:pos + 2]
            if following in (b" ", b"\t"):
                body = True
            elif following not in (b"#", b"\n", b"\r"):
                return data[:pos + 1] if body else None
        pos += 1
    return data if body and depth == 0 else None
