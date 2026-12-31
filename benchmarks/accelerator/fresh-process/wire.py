"""Read and write the study's little-endian batches. No stored indexes."""
from struct import Struct

TAGS = dict(rect=b"RECT", text=b"TEXT", reach=b"PATH", span=b"SPAN")
NAMES = {v: k for k, v in TAGS.items()}
HEAD = Struct("<4s4sII")
I32 = Struct("<i")
U32 = Struct("<I")
PAIR = Struct("<ii")
TWO = Struct("<II")
TEXT = Struct("<IIB")
WINDOW = Struct("<IIii")
HITS = Struct("<Iq")
STATS = Struct("<iiq")
EMPTY = (2147483647, -2147483648, 0)


def limits(kind, n, q):
    if kind not in TAGS:
        raise ValueError("operation")
    if kind == "reach":
        if n > 8192 or q > 8192:
            raise ValueError("graph limit")
    elif n > 131072 or q > 32768:
        raise ValueError("batch limit")


def encode(kind, data, queries):
    n, q = len(data), len(queries)
    limits(kind, n, q)
    out = bytearray(HEAD.pack(b"SB01", TAGS[kind], n, q))
    add = out.extend
    if kind == "rect":
        for k, w in data:
            add(PAIR.pack(k, w))
    elif kind == "span":
        for x in data:
            add(I32.pack(x))
    elif kind == "reach":
        if sum(map(len, data)) > 49152:
            raise ValueError("edge limit")
        for row in data:
            add(U32.pack(len(row)))
            for v in row:
                if not 0 <= v < n:
                    raise ValueError("vertex")
                add(U32.pack(v))
    else:
        if type(data) is not bytes:
            raise TypeError("byte string")
        add(data)
    for req in queries:
        a, b = req[:2]
        if kind == "reach":
            if not (0 <= a < n and 0 <= b < n):
                raise ValueError("endpoint")
        elif not 0 <= a <= b <= n:
            raise ValueError("range")
        if kind == "text":
            a, b, w = req
            if type(w) is not bytes or not 1 <= len(w) <= 64:
                raise ValueError("word")
            add(TEXT.pack(a, b, len(w)))
            add(w)
        else:
            add((WINDOW if kind == "rect" else TWO).pack(*req))
    return bytes(out)


def decode(blob):
    if len(blob) < HEAD.size:
        raise ValueError("missing header")
    magic, tag, n, q = HEAD.unpack_from(blob)
    if magic != b"SB01" or tag not in NAMES:
        raise ValueError("format")
    kind = NAMES[tag]
    limits(kind, n, q)
    view = memoryview(blob)
    pos = HEAD.size

    def take(length):
        nonlocal pos
        start = pos
        pos += length
        if pos > len(blob):
            raise ValueError("truncated")
        return view[start:pos]

    def records(fmt, count):
        return fmt.iter_unpack(take(fmt.size * count))

    if kind == "reach":
        graph = []
        edges = 0
        for _ in range(n):
            d, = U32.unpack(take(4))
            edges += d
            if edges > 49152:
                raise ValueError("edge limit")
            row = tuple(v for v, in records(U32, d))
            if any(v >= n for v in row):
                raise ValueError("vertex")
            graph.append(row)
        data = tuple(graph)
    elif kind == "rect":
        data = tuple(records(PAIR, n))
    elif kind == "span":
        data = tuple(x for x, in records(I32, n))
    else:
        data = bytes(take(n))

    if kind == "text":
        rows = []
        for _ in range(q):
            l, r, k = TEXT.unpack(take(TEXT.size))
            if not 1 <= k <= 64:
                raise ValueError("word length")
            rows.append((l, r, bytes(take(k))))
        requests = tuple(rows)
    else:
        requests = tuple(records(WINDOW if kind == "rect" else TWO, q))
    if pos != len(blob):
        raise ValueError("trailing bytes")
    if kind == "reach":
        if any(a >= n or b >= n for a, b in requests):
            raise ValueError("endpoint")
    elif any(a > b or b > n for a, b, *_ in requests):
        raise ValueError("range")
    return kind, data, requests


def output(kind, answers):
    if kind == "reach":
        return bytes(answers)
    if kind == "span":
        return b"".join(STATS.pack(*(EMPTY if a is None else (a, b, c)))
                        for a, b, c in answers)
    if kind == "text":
        return b"".join(U32.pack(x) for x in answers)
    if kind == "rect":
        return b"".join(HITS.pack(*row) for row in answers)
    raise ValueError("operation")
