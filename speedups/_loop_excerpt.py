"""Suggest a short source slice for a known, top-level Python function.

This is never an execution path by itself. The caller parses the candidate,
matches the complete function code and validates the call. Decline unusual
lexical contexts so the full module parser can decide instead.
"""


def _clear_prefix(source, stop):
    # A quote on a previous physical line must not surround an apparent
    # header. Reject continued lines and handle only standalone triple-
    # double-quoted strings. Escapes or ambiguous delimiters fall back.
    if source.find(b"\\\n", 0, stop) >= 0 or source.find(b"'''", 0, stop) >= 0:
        return False
    marker = b'"""'
    pos = 0
    while True:
        start = source.find(marker, pos, stop)
        if start == -1:
            return True
        beginning = max(pos, source.rfind(b"\n", pos, start) + 1)
        if source[beginning:start].strip(b" \t"):
            return False
        end = source.find(marker, start + 3, stop)
        if end < 0 or source.find(b"\\", start + 3, end) >= 0:
            return False
        newline = source.find(b"\n", end + 3, stop)
        if newline < 0 or source[end + 3:newline].strip(b" \t"):
            return False
        pos = newline + 1


def extract(source, first, name, last):
    """Return one possible definition, or None for the full source reader."""
    if not name.isascii() or not name.isidentifier() or not 1 <= first <= last <= len(source):
        return None
    if 13 in source:
        source = source.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    header = b"def " + name.encode("ascii") + b"("
    if first == 1:
        if not source.startswith(header):
            return None
        start = 0
    else:
        # A name may occur more than once. Count each newline just once.
        marker = b"\n" + header
        offset, previous, remaining = first - 2, 0, first - 1
        while remaining:
            at = source.find(marker, offset)
            if at < 0:
                return None
            start = at + 1
            remaining -= source.count(b"\n", previous, start)
            if remaining < 0:
                return None
            previous, offset = start, start + len(header)
    if 12 in source or 0 in source:
        return None
    if source.startswith(b"\xef\xbb\xbf"):
        return None
    # The whole module can declare a different character encoding.
    first_end = source.find(b"\n")
    second_end = source.find(b"\n", first_end + 1)
    if source.find(b"coding", 0, second_end if second_end >= 0 else len(source)) >= 0:
        return None
    if start and not _clear_prefix(source, start):
        return None
    # The loaded code supplies a lower bound on where its body ends.
    # Text inside a multiline docstring, header or expression may begin
    # at column zero before that line. It is not a top-level boundary.
    pos = start
    for _ in range(last - first):
        end = source.find(b"\n", pos)
        if end < 0:
            return None
        pos = end + 1
    while True:
        end = source.find(b"\n", pos)
        if end < 0:
            pos = len(source)
            break
        pos = end + 1
        if pos >= len(source) or source[pos] not in b" \t\n#)]}":
            break
    piece = source[start:pos]
    if piece.count(b'"""') % 2 or piece.count(b"'''") % 2 or piece.endswith(b"\\\n"):
        return None
    return piece
