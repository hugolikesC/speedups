"""Split nearby whole lines, respecting strings and bracket continuations.
Decline decorators, single-line suites, formatted strings, explicit line
joins and bare CRs. The caller still checks the loaded code.
"""

from re import finditer, fullmatch


def _offset(source, jumps):
    # Start locally for early functions, then bisect using native counts.
    span = jumps * 48
    lo, hi = 0, len(source)
    while jumps > 12 and hi - lo > 64:
        mid = min(lo + span, (lo + hi) // 2)
        count = source.count(b"\n", lo, mid)
        if count >= jumps:
            hi = mid
        else:
            jumps -= count
            lo = mid
            span *= 2
    for _ in range(jumps):
        lo = source.find(b"\n", lo, hi) + 1
        if not lo:
            return None
    return lo


def _lines(source, start):
    while start < len(source):
        end = source.find(b"\n", start + 1024) + 1 or len(source)
        yield from source[start:end].splitlines(True)
        start = end


def extract(source, first, name):
    if first < 1 or not name.isascii() or not name.isidentifier():
        return None
    if b"\r" in source and source.count(b"\r") != source.count(b"\r\n"):
        return None
    start = _offset(source, first - 1)
    if start is None:
        return None
    end = start
    depth, quote = 0, b""
    header, body = True, False
    for line in _lines(source, start):
        if end == start:
            head = fullmatch(rb"def[ \t]+(\w+)[ \t]*\([^\r\n]*\r?\n", line)
            if not head or head[1] != name.encode("ascii"):
                return None
        elif not depth and not quote:
            text = line.lstrip(b" \t")
            if not text or text.startswith((b"#", b"\r", b"\n")):
                end += len(line)
                continue
            if text.startswith(b"\f"):
                return None
            if len(text) == len(line):
                return source[start:end] if body else None
            body = True

        skip, stop = 0, len(line)
        for event in finditer(rb"""['"\\#(){}\[\]\f]""", line):
            i = event.start()
            if i < skip:
                continue
            token = event[0]
            if token == b"\\":
                if not quote:
                    return None
                skip = i + 2
            elif quote:
                if line.startswith(quote, i):
                    skip = i + len(quote)
                    quote = b""
            elif token == b"#":
                stop = i
                break
            elif token in b"\"'":
                if line[max(0, i - 2):i].lower().endswith((b"f", b"fr", b"t", b"tr")):
                    return None
                quote = token * 3 if line.startswith(token * 3, i) else token
                skip = i + len(quote)
            elif token == b"\f":
                return None
            else:
                depth += 1 if token in b"([{" else -1
                if depth < 0:
                    return None
        if len(quote) == 1:
            return None
        if header and not depth and not quote:
            if not line[:stop].rstrip().endswith(b":"):
                return None
            header = False
        end += len(line)
    return source[start:end] if body and not depth and not quote else None
