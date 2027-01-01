"""Isolate an ordinary top-level def by looking for the next unindented line.

Skip comments, strings and explicit continuations before testing a newline.
Open brackets suspend indentation rules. Decline one-line suites, decorated
starts, form feeds, bare CR, unfamiliar encodings and complex interpolation.
The caller still has to parse the excerpt and compare the loaded code.
"""

from re import finditer, fullmatch, match, search


# Runs alternate with escapes or isolated quotes. A triple opener cannot
# fall back to two single quotes if a proposed split is inside a docstring.
_FLAT = rb"""(?:[^'"{}\n\\]|\{[^'"{}\n\\]*\})*"""
_SKIP = (
    rb'#[^\n]*'
    rb"""|(?=["'])(?<![fFtT])(?<![fFtT][rR])(?:"""
    rb'"""[^"\\]*(?:(?:\\[\s\S]|"(?!""))[^"\\]*)*"""'
    rb"|'''[^'\\]*(?:(?:\\[\s\S]|'(?!''))[^'\\]*)*'''"
    rb'|"(?!"")[^"\\\n]*(?:\\(?:\r\n|[\s\S])[^"\\\n]*)*"'
    rb"|'(?!'')[^'\\\n]*(?:\\(?:\r\n|[\s\S])[^'\\\n]*)*')"
    # Same-delimiter strings can be nested inside an interpolation.
    rb"""|(?=["'])(?:(?<=[fFtT])|(?<=[fFtT][rR]))(?:"""
    rb'"(?!"")' + _FLAT + rb'"' + rb"|'(?!'')" + _FLAT + rb"')"
)
_PLAIN = rb"""[^#'"]*"""
_CLOSED = _PLAIN + rb"(?:(?:" + _SKIP + rb")" + _PLAIN + rb")*"
_EVENTS = (
    _SKIP + rb"""|(['"])|\\\r?\n|[][(){}]"""
    rb"|:(?=[ \t]*(?:#[^\n]*)?\r?\n)|\n(?=[^ \t\r\n#])"
)


def _start(source, line):
    # Narrow the search in C before stepping across the last few lines.
    low, high = 0, len(source)
    skip = line - 1
    while skip > 16 and high - low > 128:
        middle = (low + high) // 2
        count = source.count(b"\n", low, middle)
        if count >= skip:
            high = middle
        else:
            low = middle
            skip -= count
    for _ in range(skip):
        low = source.find(b"\n", low, high) + 1
        if not low:
            return -1
    return low


def extract(source, first, name):
    if first < 1 or first > len(source) or not name.isascii():
        return None
    start = _start(source, first)
    if start < 0 or not source.startswith(b"def", start):
        return None
    text = source[start:]
    header = match(rb"def[ \t]+([A-Za-z_]\w*)[ \t]*\(", text)
    if not header or header[1] != name.encode("ascii"):
        return None
    if b"\f" in source or (b"\r" in source and b"\r" in source.replace(b"\r\n", b"")):
        return None
    cookie = match(rb"(?:[^\n]*\n)??[ \t]*#[^\n]*?coding[:=][ \t]*([-\w.]+)", source)
    if cookie and cookie[1].lower() not in (b"utf-8", b"utf8", b"utf_8", b"ascii"):
        return None

    if start:
        if source.endswith((b"\\\n", b"\\\r\n"), 0, start):
            return None
        # Rule out a def inside a string. We need only check through the
        # last line that could open a multiline literal before this def.
        last = max(source.rfind(b'"""', 0, start), source.rfind(b"'''", 0, start))
        if last >= 0 and not fullmatch(_CLOSED, source[:source.find(b"\n", last) + 1]):
            return None

    stack = []
    body = None
    end = len(text)
    for event in finditer(_EVENTS, text):
        if event.lastindex:  # A quote without an unambiguous closing delimiter.
            return None
        token = event[0]
        if token in (b"(", b"[", b"{"):
            stack.append(token)
        elif token in (b")", b"]", b"}"):
            if not stack or stack.pop() + token not in (b"()", b"[]", b"{}"):
                return None
        elif not stack:
            if token == b":" and body is None:
                body = event.end()
            elif token == b"\n":
                end = event.end()
                break
    if stack or body is None or not search(rb"(?m)^[ \t]+[^ \t\r\n#]", text[body:end]):
        return None
    return text[:end]
