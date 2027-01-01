"""Locate one ordinary top-level def without splitting the module into lines.

Estimate its byte offset from a prefix sample, then correct using exact LF
counts. Scan only the candidate for a dedent outside strings and brackets.
Decline ambiguous quote prefixes, bare CR, explicit line continuations,
decorators and single-line suites. The caller still verifies the code.
"""

from re import finditer


def _offset(source, first):
    lo, hi, need = 0, len(source), first - 1
    if need < 0 or need >= hi:
        return -1
    if need > 8:
        sample = min(1024, hi)
        lines = source.count(b"\n", 0, sample)
        probe = min(hi, sample * need // max(1, lines))
        if lines < need:
            lo, need = sample, need - lines
        else:
            hi = sample
        while need > 8:
            # Resolve small overshoots backwards from the known count.
            seen = source.count(b"\n", lo, probe)
            if seen < need:
                lo, need = probe, need - seen
            elif seen - need < 8:
                for _ in range(seen - need + 1):
                    probe = source.rfind(b"\n", lo, probe)
                return probe + 1
            else:
                hi = probe
            if hi - lo < need:
                return -1
            # Limit forward growth when the target is near the beginning.
            probe = min(2 * lo, (lo + hi) // 2) if lo else hi // 2
    for _ in range(need):
        lo = source.find(b"\n", lo, hi) + 1
        if not lo:
            return -1
    return lo


# Group 1 marks indentation on a line with code. Group 2 starts a string
# consumed as one token, so a column-zero line of a docstring is invisible.
_EVENTS = (
    rb"(?m)^([ \t]*)(?=[^ \t\r\n#])|#[^\n]*|"
    rb'''("{3}|'{3}|["'])[^"'\\]*(?:(?:\\[\s\S]|(?!\2)["'])[^"'\\]*)*\2|'''
    rb'''[()[\]{}:'"\\]'''
)


def extract(source, first, name):
    start = _offset(source, first)
    if start < 0 or not source.startswith((b"def ", b"def\t"), start):
        return None
    line = source.find(b"\n", start)
    if line < 0 or not name.isascii():
        return None
    label, opening, _ = source[start+3:line].partition(b"(")
    if not opening or label.strip() != name.encode("ascii"):
        return None
    if b"\r" in source and source.count(b"\r") != source.count(b"\r\n"):
        return None
    if start and (source.count(b'"""', 0, start) | source.count(b"'''", 0, start)) & 1:
        return None

    depth = 0
    end = len(source)
    colon = body = False
    for event in finditer(_EVENTS, memoryview(source)[start:]):
        pos = start + event.start()
        if event.lastindex == 1:
            if pos == start or depth:
                continue
            if event.start() == event.end():
                end = pos
                break
            if not colon:
                return None
            body = True
        elif event.lastindex != 2:
            c = source[pos]
            if c in b"([{":
                depth += 1
            elif c in b")]}":
                depth -= 1
                if depth < 0:
                    return None
            elif c == ord(":") and not depth and not colon:
                line = source.find(b"\n", pos)
                if line < 0 or source[pos+1:line].partition(b"#")[0].strip():
                    return None
                colon = True
            elif c in b"'\"\\":
                return None
    return source[start:end] if body and not depth else None
