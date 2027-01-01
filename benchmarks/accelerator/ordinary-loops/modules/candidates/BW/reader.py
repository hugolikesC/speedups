"""Count newlines up to a likely header, then scan locally for a logical dedent.
Trust the supplied top-level line. The caller must parse and compare code.
Decline decorators, type parameters, unusual encodings and formatted strings.
"""

from re import finditer, match


def _locate(data, lines, header):
    if not lines:
        return 0
    guess = data.find(b"\n" + header, lines - 1) + 1
    if guess and data.count(b"\n", 0, guess) == lines:
        return guess
    # Narrow the search by bytes until only a few newline finds remain.
    lo, hi = 0, len(data)
    while lines > 8:
        if hi - lo < lines:
            return None
        mid = (lo + hi) // 2
        count = data.count(b"\n", lo, mid)
        if count >= lines:
            hi = mid
        else:
            lo, lines = mid, lines - count
    for _ in range(lines):
        lo = data.find(b"\n", lo, hi) + 1
        if not lo:
            return None
    return lo


def _end(data, start):
    depth, skip = 0, start
    markers = rb"""[]['"(){}#\\\f]|\n(?=[^ \t\r\n\f#])"""
    for token in finditer(markers, memoryview(data)[start:]):
        i = start + token.start()
        if i < skip:
            continue
        c = data[i]
        if c == 10:
            if not depth:
                return i + 1
        elif c in b"([{":
            depth += 1
        elif c in b")]}":
            depth -= 1
            if depth < 0:
                return None
        elif c == 35:  # Comment, including any quotes or brackets.
            skip = data.find(b"\n", i)
            if skip < 0:
                break
        elif c == 92:  # Explicit line continuation.
            skip = i + (3 if data.startswith(b"\\\r\n", i) else 2)
        elif c == 12:  # A form feed may change indentation.
            return None
        else:
            if data[i - 1] in b"fFtT" or data[i - 1] in b"rR" and data[i - 2] in b"fFtT":
                return None
            quote = data[i:i + 1]
            if data.startswith(quote * 3, i):
                quote *= 3
            pos = i + len(quote)
            while True:
                close = data.find(quote, pos)
                if close < 0:
                    return None
                j = close
                while data[j - 1] == 92:
                    j -= 1
                if (close - j) % 2 == 0:
                    skip = close + len(quote)
                    break
                pos = close + 1
    return None if depth else len(data)


def extract(source, first, name):
    if not 1 <= first <= len(source) or not name.isascii() or not name.isidentifier():
        return None
    if b"\r" in source and source.count(b"\r") != source.count(b"\r\n"):
        return None
    if source[0] in b"# \t\f\r\n":
        cookie = match(rb"(?:[ \t\f]*(?:#[^\n]*)?\r?\n)?[ \t\f]*#[^\n]*?coding[:=][ \t]*([-\w.]+)", source)
        if cookie and cookie[1].lower() not in (b"utf-8", b"utf8", b"ascii"):
            return None
    key = name.encode("ascii")
    header = b"def " + key + b"("
    start = _locate(source, first - 1, header)
    if start is None:
        return None
    if not source.startswith(header, start):
        alt = match(rb"def[ \t]+(\w+)[ \t]*\(", memoryview(source)[start:])
        if not alt or alt[1] != key:
            return None
    end = _end(source, start)
    return None if end is None else source[start:end]
