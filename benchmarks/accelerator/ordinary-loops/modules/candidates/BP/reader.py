"""Extract a candidate function from a trusted module at a known def line.

Locate the line by counting newlines in blocks. Scan only the requested
definition for punctuation and indentation. A quoted string, open bracket
or explicit continuation can carry a statement across a column-zero line.
Decline decorators, single-line suites, bare CR and incomplete constructs.
The caller still verifies syntax, identity and compiled code.
"""

from re import finditer, match


_HEADER = rb"def[ \t]+([A-Za-z_]\w*)[ \t]*\("
# Capture indentation only when the next line contains code. An empty
# capture signals a dedent, while a missing capture means blank or comment.
_EVENT = rb"\n(?:([ \t]*)(?=[^ \t\r\n#]))?|[][\\(){}'\"#:\f]"


def _offset(source, lines):
    lo, hi = 0, len(source)
    while lines > 16 and hi - lo > 32:
        mid = lo + min((hi - lo) // 2, 48 * lines)
        count = source.count(b"\n", lo, mid)
        if count >= lines:
            hi = mid
        else:
            lo = mid
            lines -= count
    for _ in range(lines):
        lo = source.find(b"\n", lo, hi) + 1
        if not lo:
            return None
    return lo


def extract(source, first, name):
    if first < 1 or first > len(source) or not name.isascii():
        return None
    if b"\r" in source and source.count(b"\r") != source.count(b"\r\n"):
        return None
    start = _offset(source, first - 1)
    if start is None:
        return None
    view = memoryview(source)
    head = match(_HEADER, view[start:])
    if not head or head[1] != name.encode("ascii"):
        return None

    # A stale location can fall inside a triple-quoted example. Decline
    # odd delimiter counts even when comments could explain the imbalance.
    if start and (source.count(b'"""', 0, start) % 2 or source.count(b"'''", 0, start) % 2):
        return None
    origin = start + head.end() - 1
    stack = []
    quote = None
    comment = colon = body = False
    skip = 0
    for event in finditer(_EVENT, view[origin:]):
        pos = origin + event.start()
        if pos < skip:
            continue
        ch = source[pos:pos + 1]
        if comment and ch != b"\n":
            continue
        if ch == b"\\":
            skip = pos + (3 if source.startswith(b"\\\r\n", pos) else 2)
        elif quote:
            if source.startswith(quote, pos):
                skip = pos + len(quote)
                quote = None
            elif ch == b"\n" and len(quote) == 1:
                return None
        elif ch == b"\n":
            comment = False
            if stack:
                continue
            if not colon:
                return None
            if event[1] == b"":
                return source[start:pos + 1] if body else None
            if event[1] is not None:
                body = True
        elif ch == b"#":
            comment = True
        elif ch in (b"'", b'"'):
            quote = ch * 3 if source.startswith(ch * 3, pos) else ch
            skip = pos + len(quote)
        elif ch in b"([{":
            stack.append(ch)
        elif ch in b")]}":
            if not stack or stack.pop() + ch not in (b"()", b"[]", b"{}"):
                return None
        elif ch == b":" and not stack and not colon:
            if not match(rb"[ \t]*(?:#[^\r\n]*)?\r?\n", view[pos + 1:]):
                return None
            colon = True
        elif ch == b"\f":
            return None
    return source[start:] if body and not stack and not quote else None
