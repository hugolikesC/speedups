"""Locate a trusted top-level def at a known physical line.

Split once to index lines. Scan only the chosen definition, tracking
strings and open brackets so an apparent dedent inside either is harmless.
Decline decorators, inline suites, explicit line joins, formatted strings
and unfamiliar encodings. The caller must parse and verify the excerpt
against the loaded function, including nested code.
"""

from re import finditer, match


def extract(source, first, name):
    start = first - 1
    if start < 0 or not name.isascii():
        return None
    lines = source.splitlines(True)
    if start >= len(lines):
        return None
    head = match(rb"def[ \t]+([a-zA-Z_]\w*)[ \t]*\(", lines[start])
    if not head or head[1] != name.encode("ascii"):
        return None
    for line in lines[:2]:
        if b"coding" not in line:
            continue
        cookie = match(rb"[ \t\f]*#.*?coding[:=][ \t]*([-\w.]+)", line)
        if cookie and cookie[1].lower() not in (b"utf-8", b"utf8", b"ascii"):
            return None

    header = True
    brackets = []
    quote = b""
    end = None
    for index in range(start, len(lines)):
        line = lines[index]
        if line.endswith(b"\r") or b"\f" in line:
            return None
        if not header:
            if not brackets and not quote:
                text = line.lstrip(b" \t")
                if not text or text[0] in b"#\r\n":
                    continue
                if len(text) == len(line):
                    break
            end = index + 1

        skip = 0
        for marker in finditer(rb"""['"\\#(){}\[\]:]""", line):
            pos = marker.start()
            if pos < skip:
                continue
            char = marker[0]
            if quote:
                if char == b"\\":
                    skip = pos + 2
                elif line.startswith(quote, pos):
                    skip = pos + len(quote)
                    quote = b""
            elif char == b"#":
                break
            elif char in (b"'", b'"'):
                prefix = line[max(0, pos - 2):pos].lower()
                if prefix.endswith((b"f", b"fr", b"t", b"tr")):
                    return None
                triple = char * 3
                quote = triple if line.startswith(triple, pos) else char
                skip = pos + len(quote)
            elif char == b"\\":
                return None
            elif char in b"([{":
                brackets.append(char)
            elif char in b")]}":
                if not brackets or brackets.pop() + char not in (b"()", b"[]", b"{}"):
                    return None
            elif header and not brackets:  # The colon ending the signature.
                tail = line[pos + 1:].lstrip(b" \t\r\n")
                if tail and not tail.startswith(b"#"):
                    return None
                header = False
                break
        if len(quote) == 1 or (header and not quote and not brackets):
            return None

    if end is None or header or quote or brackets:
        return None
    return b"".join(lines[start:end])
