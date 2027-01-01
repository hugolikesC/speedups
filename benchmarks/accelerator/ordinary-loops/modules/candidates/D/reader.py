"""Find a top-level function without parsing its surrounding module.

Split only through the supplied line. A physical line can end the function
only outside strings and continuations, at bracket depth zero. A prefix
with triple quotes gets a separate string check to reject apparent headers
inside documentation. Decline uncertain quoting, unfamiliar encodings,
one-line suites and decorators. The caller still verifies syntax and code.
"""

from re import finditer, match


_QUOTES = rb"""['"#\\]"""
_BODY = _QUOTES + rb"|[][(){}:]|\n(?=[^ \t\r\n#])"


def _end(text, prefix=False):
    """Skip quoted text and comments. A prefix needs only a quote check."""
    quote = b""
    skip = depth = 0
    body = None
    for token in finditer(_QUOTES if prefix else _BODY, text):
        pos = token.start()
        if pos < skip:
            continue
        char = token[0]
        if char == b"\\":
            # An escaped newline also suppresses a possible line boundary.
            skip = pos + (3 if text.startswith(b"\r\n", pos + 1) else 2)
        elif quote:
            if text.startswith(quote, pos):
                skip = pos + len(quote)
                quote = b""
        elif char == b"#":
            skip = text.find(b"\n", pos)
            if skip < 0:
                break
        elif char in (b"'", b'"'):
            # Interpolated strings can contain nested strings and comments.
            if text[max(0, pos - 2):pos].lower().endswith((b"f", b"fr", b"t", b"tr")):
                return None
            quote = char * 3 if text.startswith(char * 3, pos) else char
            skip = pos + len(quote)
        elif char in b"([{":
            depth += 1
        elif char in b")]}":
            depth -= 1
            if depth < 0:
                return None
        elif depth == 0 and char == b":" and body is None:
            newline = text.find(b"\n", pos)
            if newline < 0:
                return None
            tail = text[pos + 1:newline].strip()
            if tail and not tail.startswith(b"#"):
                return None
            body = newline + 1
        elif depth == 0 and char == b"\n":
            return pos + 1 if body is not None and pos >= body else None
    if quote or depth:
        return None
    if prefix or (body is not None and body < len(text)):
        return len(text)
    return None


def extract(source, first, name):
    if not 1 <= first <= len(source) or not name.isascii():
        return None
    if b"\f" in source or (b"\r" in source and
                           source.count(b"\r") != source.count(b"\r\n")):
        return None
    cookie = match(rb"(?:[^\n]*\n)??[ \t]*#[^\n]*?coding[:=][ \t]*([-\w.]+)", source)
    if cookie and cookie[1].lower() not in (b"utf-8", b"utf8", b"utf_8", b"ascii"):
        return None

    lines = source.split(b"\n", first - 1)
    if len(lines) != first:
        return None
    text = lines[-1]
    del lines
    header = match(rb"def[ \t]+([A-Za-z_][A-Za-z_0-9]*)[ \t]*\(", text)
    if not header or header[1] != name.encode("ascii"):
        return None
    start = len(source) - len(text)
    if source.endswith((b"\\\n", b"\\\r\n"), 0, start):
        return None
    # A single module docstring need not force a scan of all later code.
    last = source.rfind(b'"""', 0, start)
    last = max(last, source.rfind(b"'''", last + 1, start))
    if last >= 0:
        boundary = source.find(b"\n", last)
        if _end(source[:boundary], True) is None:
            return None
    end = _end(text)
    return None if end is None else text[:end]
