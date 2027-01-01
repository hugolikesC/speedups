"""Slice an ordinary top-level def from trusted LF or CRLF Python bytes.

Check a literal header's line number, then walk indented logical lines.
Comments and quoted spans hide punctuation, including apparent definitions.
Decline decorated starts, inline suites and explicit line continuations.
Exotic encodings and nested f-strings can defeat this lexical check.
The caller must parse the result and verify the entire loaded code recursively.
"""

from re import finditer, match


# A quoted span consumes ordinary runs, escapes and nonclosing quotes.
# At end of input group 2 is absent if the closing delimiter was missing.
_TEXT = rb"""(?s)#[^\n]*|("{3}|'{3}|['"])[^\\'"]*(?:(?:\\.|(?!\1)['"])[^\\'"]*)*(?:(\1)|\Z)"""
_TOKENS = _TEXT + rb"""|[][(){}\\\n'"]"""


def _start(source, first, key):
    literal = b"def " + key + b"("
    if first == 1:
        pos = 0
    else:
        pos = source.find(b"\n" + literal, first - 2) + 1
        if pos and source.count(b"\n", 0, pos) == first - 1:
            return pos
        # For repeated names or odd spacing, bisect by newline counts
        # before looking up the last few line breaks directly.
        pos, hi, left = 0, len(source), first - 1
        while left > 8:
            if hi - pos < left:
                return None
            mid = (pos + hi) // 2
            count = source.count(b"\n", pos, mid)
            if count < left:
                pos, left = mid, left - count
            else:
                hi = mid
        for _ in range(left):
            pos = source.find(b"\n", pos) + 1
            if not pos:
                return None
    if source.startswith(literal, pos):
        return pos
    head = match(rb"def[ \t]+([A-Za-z_]\w*)[ \t]*\(", memoryview(source)[pos:])
    return pos if head and head[1] == key else None


def extract(source, first, name):
    if not 1 <= first <= len(source) + 1 or not name.isascii() or not name.isidentifier():
        return None
    if b"\r" in source and source.count(b"\r") != source.count(b"\r\n"):
        return None
    start = _start(source, first, name.encode("ascii"))
    if start is None:
        return None

    # A single-quoted literal can reach this line only via a backslash.
    if source.endswith((b"\\\n", b"\\\r\n"), 0, start):
        return None
    if source.find(b'"""', 0, start) >= 0 or source.find(b"'''", 0, start) >= 0:
        for token in finditer(_TEXT, memoryview(source)[:start]):
            if token.end() == start:
                return None

    line = start
    depth = 0
    comment = end = None
    for token in finditer(_TOKENS, memoryview(source)[start:]):
        i = start + token.start()
        c = source[i]
        if c in b"([{":
            depth += 1
        elif c in b")]}":
            depth -= 1
            if depth < 0:
                return None
        elif c == 35:  # comment
            comment = i
        elif c == 10:  # LF
            if not depth:
                if line == start:
                    if not source[line:comment or i].rstrip().endswith(b":"):
                        return None
                elif source[line:comment or i].strip():
                    end = i + 1
                line = i + 1
                if line < len(source) and source[line] not in b" \t#\r\n":
                    break
            comment = None
        elif c == 92 or token.start(2) < 0:  # backslash or unfinished quote
            return None
    else:
        if depth:
            return None
        if line > start and source[line:comment].strip():
            end = len(source)
    return source[start:end] if end is not None else None
