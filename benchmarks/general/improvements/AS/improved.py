"""Materialize two independent byte projections over a buffered window."""

from itertools import repeat


def _words(line):
    return len(line.split())


def _letters(line):
    return len(line) - line.count(32)


def _text_columns(rows):
    # In base 256 each subtraction is nonnegative, so no lane borrows.
    n = len(rows)
    sizes = int.from_bytes(bytes(map(len, rows)), "little")
    spaces = int.from_bytes(bytes(map(bytes.count, rows, repeat(32))), "little")
    letters = (sizes - spaces).to_bytes(n, "little")
    # Add boundary separators to catch empty lines and leading/trailing blanks.
    if b"  " in b" ".join([b"", *rows, b""]):
        words = bytes(map(_words, rows))
    else:
        ones = int.from_bytes(b"\x01" * n, "little")
        words = (spaces + ones).to_bytes(n, "little")
    return words, letters


def _pair(x, y, high, low):
    # Compare unsigned byte lanes without borrowing across byte boundaries.
    diff = x ^ y
    lower_ge = (x | high) - (y & low)
    ge = (lower_ge ^ (diff & (x ^ lower_ge))) & high
    exchange = diff & ((ge >> 7) * 255)
    return x ^ exchange, y ^ exchange


def _extrema(rows, width):
    n = len(rows)
    flat = b"".join(rows)
    high = int.from_bytes(b"\x80" * n, "little")
    low = high - (high >> 7)

    def column(j):
        return int.from_bytes(flat[j::width], "little")

    if width & 1:
        small = large = column(0)
        start = 1
    else:
        small, large = _pair(column(0), column(1), high, low)
        start = 2
    for j in range(start, width, 2):
        a, b = _pair(column(j), column(j + 1), high, low)
        small = _pair(small, a, high, low)[0]
        large = _pair(large, b, high, low)[1]
    return small.to_bytes(n, "little"), large.to_bytes(n, "little")


def _columns(kind, rows, first, second):
    # Reserve bulk layout conversion for batches with enough parallel rows.
    n = len(rows)
    if n >= 64:
        if kind == "copy":
            if n <= 4096:
                return _text_columns(rows)
            # Limit each joined block to about one MiB, even for long lines.
            words, letters = bytearray(), bytearray()
            for i in range(0, n, 4096):
                w, c = _text_columns(rows[i:i + 4096])
                words.extend(w)
                letters.extend(c)
            return words, letters
        if kind == "levels":
            width = len(rows[0])
            if width <= n and n * width <= 1 << 20 and len(set(map(len, rows))) == 1:
                return _extrema(rows, width)
    return bytearray(map(first, rows)), bytearray(map(second, rows))


def _writable(data):
    return memoryview(data if type(data) is bytearray else bytearray(data))


def _patched_window(source, left, right, pending):
    rows = source[left:right]
    for start, patch in pending:
        begin, end = max(left, start), min(right, start + len(patch))
        if begin < end:
            if type(rows) is tuple:
                rows = list(rows)
            rows[begin - left:end - left] = patch[begin - start:end - start]
    return rows


def improved(payload):
    kind, source, requests = payload
    if kind == "copy":
        functions = _words, _letters
    elif kind == "levels":
        functions = min, max
    elif kind == "bitmap":
        functions = int.bit_count, int.bit_length
    else:
        raise ValueError(kind)

    n = len(source)
    first, second = functions
    a = b = None
    pending = []
    answers = []
    for mode, edits, lo, hi in requests:
        # A final complete patch dominates all earlier writes in this request.
        if edits and len(edits[-1][1]) == n:
            source = edits[-1][1]
            a = b = None
            pending.clear()
            answers.append(bytes(map(functions[mode], source[lo:hi])))
            continue

        for edit in edits:
            start, patch = edit
            size = len(patch)
            if size == n:
                source = patch
                a = b = None
                pending.clear()
                continue
            if not size:
                continue
            if source is not None:
                # Only a future miss needs the edited row directory.
                pending.append(edit)
                if a is None or start >= right or start + size <= left:
                    continue
                begin = max(start, left)
                patch = patch[begin - start:min(right - start, size)]
                start = begin - left
                size = len(patch)

            if size == 1:
                value = patch[0]
                a[start] = first(value)
                b[start] = second(value)
            elif size <= 8:
                for value in patch:
                    a[start] = first(value)
                    b[start] = second(value)
                    start += 1
            else:
                u, v = _columns(kind, patch, first, second)
                a[start:start + size] = u
                b[start:start + size] = v
                del u, v

        if hi == lo:
            answers.append(b"")
        else:
            if a is None or lo < left or hi > right:
                span = min(n, 4 * (hi - lo))
                left = max(0, min(n - span, (lo + hi - span) // 2))
                right = left + span
                if pending and span < n and len(pending) <= 8:
                    # A short log is cheaper to intersect than to expand into
                    # a complete row directory for every small edited job.
                    rows = _patched_window(source, left, right, pending)
                else:
                    if pending:
                        if type(source) is tuple:
                            source = list(source)
                        for start, patch in pending:
                            source[start:start + len(patch)] = patch
                        pending.clear()
                    rows = source if span == n else source[left:right]
                a, b = _columns(kind, rows, first, second)
                del rows
                a = _writable(a)
                b = _writable(b)
                if span == n:
                    source = None
            answers.append((b if mode else a)[lo - left:hi - left].tobytes())
    return tuple(answers)
