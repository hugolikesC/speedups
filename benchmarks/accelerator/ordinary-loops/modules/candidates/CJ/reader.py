"""Extract ordinary ASCII def blocks from LF source at an exact line.

Find the header with a byte search and verify its line number. Skip simple
triple-quoted statements as units. Decline ambiguous quoting, explicit line
continuations, decorators at the requested line and single-line bodies.
"""

from re import sub

_TRIPLES = (b'"""', b"'''")
_STRINGS = rb'"(?:[^"\\]|\\.)*"|' rb"'(?:[^'\\]|\\.)*'"


def _outside_string(data, stop):
    # A candidate line could itself be text in an earlier multiline string.
    # Keep a cursor for each delimiter so each search moves only forward.
    if data.find(b"\\\n", 0, stop) >= 0:
        return False
    a = data.find(_TRIPLES[0], 0, stop)
    b = data.find(_TRIPLES[1], 0, stop)
    while a >= 0 or b >= 0:
        pos = a if b < 0 or 0 <= a < b else b
        lead = data[data.rfind(b"\n", 0, pos) + 1:pos].strip()
        if lead and (not lead.endswith(b"=") or any(c in lead for c in b"#'\"")):
            return False
        end = data.find(data[pos:pos + 3], pos + 3, stop)
        if end < 0 or data[end - 1:end] == b"\\":
            return False
        if 0 <= a < end + 3:
            a = data.find(_TRIPLES[0], end + 3, stop)
        if 0 <= b < end + 3:
            b = data.find(_TRIPLES[1], end + 3, stop)
    return True


def extract(source, first, name):
    if not name.isascii() or not name.isidentifier() or first < 1:
        return None
    if not source.isascii() or b"\r" in source or b"\f" in source:
        return None
    head = b"def " + name.encode("ascii") + b"("
    start = 0
    remaining = first - 1
    while remaining > 0:
        found = source.find(b"\n" + head, start)
        if found < 0:
            return None
        remaining -= source.count(b"\n", start, found + 1)
        start = found + 1
    if remaining or not source.startswith(head, start) or not _outside_string(source, start):
        return None

    pos, depth = start, 0
    header, body = True, False
    while pos < len(source):
        if pos != start and not depth and source[pos] not in b" \t#\n":
            break
        end = source.find(b"\n", pos)
        if end < 0:
            end = len(source)
        line = source[pos:end]
        clean = line.lstrip(b" \t")
        if not clean or clean.startswith(b"#"):
            pos = end + 1
            continue
        body = not header
        if clean.startswith(_TRIPLES):
            if header or depth:
                return None
            close = source.find(clean[:3], end - len(clean) + 3)
            if close < 0 or source[close - 1:close] == b"\\":
                return None
            pos = close + 3
            end = source.find(b"\n", pos)
            if end < 0:
                end = len(source)
            if source[pos:end].partition(b"#")[0].strip():
                return None
            pos = end + 1
            continue

        # Only an unindented line outside brackets can end the function.
        if b"'" in line or b'"' in line:
            if b'"""' in line or b"'''" in line:
                return None
            line = sub(_STRINGS, b"0", line)
        code = line.partition(b"#")[0].rstrip()
        if b"\\" in code or b"'" in code or b'"' in code:
            return None
        depth += code.count(b"(") + code.count(b"[") + code.count(b"{")
        depth -= code.count(b")") + code.count(b"]") + code.count(b"}")
        if depth < 0:
            return None
        if header and not depth:
            if not code.endswith(b":"):
                return None
            header = False
        pos = end + 1
    return source[start:pos] if body and not depth else None
