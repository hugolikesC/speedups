"""Locate a top-level definition by spelling and verify its physical line.

Split to the requested line only if the ordinary spelling misses or finds a
different occurrence. Skip comments and quoted strings before treating an
unindented line as a boundary. Decline unfamiliar encodings, one-line suites,
decorator starts and incomplete headers. The caller still verifies the code.
"""

import re


# Backslashes consume their next character even in a raw string. Keep the
# alternatives disjoint so a partial triple quote cannot become an empty string.
_SKIP = (
    rb'#[^\n]*|\\\r?\n'
    rb'''|"""[^"\\]*(?:(?:\\[\s\S]|"(?!""))[^"\\]*)*"""'''
    rb"""|'''[^'\\]*(?:(?:\\[\s\S]|'(?!''))[^'\\]*)*'''"""
    rb'''|"(?!"")[^"\\\r\n]*(?:\\(?:\r\n|[^\r])[^"\\\r\n]*)*"'''
    rb"""|'(?!'')[^'\\\r\n]*(?:\\(?:\r\n|[^\r])[^'\\\r\n]*)*'"""
)
_PREFIX = rb"""(?:[^#'"\\]+|""" + _SKIP + rb")*"
_EVENTS = _SKIP + rb"""|[()\[\]{}:'"\\]|\n(?=[^ \t\r\n#])"""
_SUITE = rb'[ \t]*(?:#[^\n]*)?\r?\n(?:[ \t]*(?:#[^\n]*)?\r?\n)*[ \t]+(?=[^ \t\r\n#])'
_COOKIE = rb'(?:[ \t]*(?:#[^\n]*)?\r?\n)?[ \t]*#[^\n]*?coding[:=][ \t]*([-\w.]+)'


def extract(source, first, name):
    if not 1 <= first <= len(source) or not name.isascii() or not name.isidentifier():
        return None
    if b'\f' in source or (b'\r' in source and source.count(b'\r') != source.count(b'\r\n')):
        return None
    if source[0] in b'# \t\r\n':
        cookie = re.match(_COOKIE, source)
        if cookie and cookie[1].lower() not in (b'utf-8', b'utf8', b'utf_8', b'ascii'):
            return None

    key = name.encode('ascii')
    spelling = b'def ' + key + b'('
    start = 0 if first == 1 else source.find(b'\n' + spelling) + 1
    if source.count(b'\n', 0, start) != first - 1:
        parts = source.split(b'\n', first - 1)
        if len(parts) != first:
            return None
        start = len(source) - len(parts[-1])
        del parts
    text = memoryview(source)[start:]
    if not source.startswith(spelling, start):
        head = re.match(rb'def[ \t]+([a-zA-Z_]\w*)[ \t]*\(', text)
        if not head or head[1] != key:
            return None

    # Only multiline literals can enclose a plausible definition on its own line.
    prefix = source[:start]
    if b'"""' in prefix or b"'''" in prefix or prefix.endswith((b'\\\n', b'\\\r\n')):
        if re.match(_PREFIX, prefix).end() != start:
            return None

    depth = 0
    suite = False
    for token in re.finditer(_EVENTS, text):
        if token.end() - token.start() > 1:
            continue
        c = token[0]
        if c in b'([{':
            depth += 1
        elif c in b')]}':
            depth -= 1
            if depth < 0:
                return None
        elif c in (b"'", b'"', b'\\'):
            return None
        elif c == b':' and not depth and not suite:
            if not re.match(_SUITE, text[token.end():]):
                return None
            suite = True
        elif c == b'\n' and not depth:
            return source[start:start + token.end()] if suite else None
    return source[start:] if suite and not depth else None
