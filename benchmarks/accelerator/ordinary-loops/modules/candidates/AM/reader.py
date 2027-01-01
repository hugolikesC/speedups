"""Extract an ordinary top-level def from a trusted LF or CRLF module.

Locate the name first, then count newlines only up to candidate headers.
Skip strings, comments and explicit continuations when looking for the
next unindented statement. A possible multiline string before the header
requires checking its context too. Decline a BOM, unusual encodings,
form feeds, bare CR and incomplete quoted or bracketed expressions.

This is a lexical shortcut. The caller must parse the returned bytes and
compare the complete function code with the loaded implementation.
"""

import re


# Consume an entire quoted string, including escaped quotes. Group 2
# marks a string cut short by the end of the supplied view.
_SKIP = rb"""#[^\n]*|\\\r?\n|('{3}|"{3}|['"])(?:[^'"\\]+|\\(?:[\s\S]|\Z)|(?!\1)['"])*(?:\1|(\Z))"""
_EVENTS = _SKIP + rb"""|[(){}\[\]:]|\n(?=[^ \t\r\n#])"""


def _in_code(source, start):
    # Only a triple quote or line continuation can carry a simple string
    # onto the target line. End the check after the last such marker.
    last = max(source.rfind(b"'''", 0, start), source.rfind(b'"""', 0, start),
               source.rfind(b'\\\n', 0, start))
    if 13 in source:
        last = max(last, source.rfind(b'\\\r\n', 0, start))
    if last >= 0:
        for token in re.finditer(_SKIP, memoryview(source)[:start]):
            if token.end() == start:
                return False
            if token.end() > last:
                break
    return True


def _locate(source, first, name):
    # Include '(' so a common name prefix does not trigger line counts.
    header = b'def ' + name + b'('
    if first == 1:
        if source.startswith(header):
            return 0, len(header)
    else:
        hit = source.find(b'\n' + header, first - 2)
        if hit >= 0 and source.count(b'\n', 0, hit + 1) == first - 1:
            return hit + 1, hit + 1 + len(header)

    # Repeated names or different spacing. Never accept a nearby line.
    previous = 0
    for match in re.finditer(rb'(?m)^def[ \t]+(\w+)[ \t]*\(', source):
        if match[1] == name:
            first -= source.count(b'\n', previous, match.start())
            if first == 1:
                return match.span()
            if first < 1:
                break
            previous = match.start()
    return None


def extract(source, first, name):
    if not 1 <= first <= len(source) or not name.isascii() or not name.isidentifier():
        return None
    location = _locate(source, first, name.encode('ascii'))
    if location is None:
        return None
    start, pos = location
    if source.startswith(b'\xef\xbb\xbf') or 12 in source:
        return None
    if 13 in source and source.count(b'\r') != source.count(b'\r\n'):
        return None
    if source.startswith((b'#', b' ', b'\n', b'\r', b'\t')):
        cookie = re.match(rb'(?:[ \t]*(?:#[^\n]*)?\r?\n)??[ \t]*#.*?coding[:=][ \t]*([-\w.]+)', source)
        if cookie and cookie[1].lower() not in (b'utf8', b'utf-8', b'ascii'):
            return None
    if start and not _in_code(source, start):
        return None

    depth = 1  # The header includes the opening parenthesis.
    colon = False
    end = len(source)
    for event in re.finditer(_EVENTS, memoryview(source)[pos:]):
        char = source[pos + event.start()]
        if event.start(2) >= 0:
            return None
        if char in b'([{':
            depth += 1
        elif char in b')]}':
            depth -= 1
            if depth < 0:
                return None
        elif not depth:
            if char == 58:
                colon = True
            elif char == 10:
                end = pos + event.end()
                break
    return source[start:end] if colon and not depth else None
