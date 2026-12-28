"""Synthetic exact edit boundaries with no word or file-history dependencies."""
from hashlib import sha256
from random import Random

KINDS = ("bytes", "Latin1", "BMP", "wide", "mixed")
PROFILES = ("identity", "equal", "start", "middle", "end", "insert", "delete",
            "append", "separated", "rewrite")
SIZES = ((33, 64), (4097, 8), (65537, 2))
ASCII = bytes(i & 127 for i in range(256))


def scalar(old, new):
    b, q = len(old), len(new)
    if old is new:
        return b, b, q, q
    a = 0
    while a < b and a < q and old[a] == new[a]:
        a += 1
    while b > a and q > a and old[b-1] == new[q-1]:
        b -= 1
        q -= 1
    return a, b, a, q


def power(old, new):
    """Exact reference using descending powers to one, prefix first."""
    b, q = len(old), len(new)
    span = min(b, q)
    if not span or old is new:
        return span, b, span, q
    same = old[0] == new[0]
    if same:
        if (b <= q and new.startswith(old)) or (q < b and old.startswith(new)):
            return span, b, span, q
    elif old[b-1] != new[q-1]:
        return 0, b, 0, q
    data = memoryview(old) if type(old) is bytes else old
    a = 0
    if same:
        step = 1 << (span.bit_length() - 1)
        while step:
            if step <= span - a and new.startswith(data[a:a+step], a):
                a += step
            step //= 2
    remaining = span - a - (b == q)
    if remaining and old[b-1] == new[q-1]:
        step = 1 << (remaining.bit_length() - 1)
        while step:
            if step <= remaining and new.endswith(data[b-step:b], a, q):
                b -= step
                q -= step
                remaining -= step
            step //= 2
    return a, b, a, q


def make_pair(kind, n, profile, rng):
    raw = rng.randbytes(n).replace(b"\xff", b"\0")
    if kind == "bytes":
        old, mark = raw, b"\xff"
    elif kind == "mixed":
        old, mark = raw.translate(ASCII).decode("ascii"), "\U0010ffff"
    else:
        first, mark = {"Latin1": ("é", "ÿ"), "BMP": ("Ω", "漢"),
                       "wide": ("𐐷", "\U0010ffff")}[kind]
        old = first + raw[1:].decode("latin1")
    if profile in ("identity", "equal"):
        new = old if profile == "identity" else (old[:1] + old)[1:]
        if (new is old) != (profile == "identity"):
            raise ValueError("identity control unsupported")
        return old, new, (n, n, n, n)
    if profile in ("append", "insert", "delete"):
        i = n if profile == "append" else n // 3
        added = old[:i] + mark * 3 + old[i:]
        if profile == "delete":
            return added, old, (i, i+3, i, i)
        return old, added, (i, i, i, i+3)
    if profile == "rewrite":
        # Both ends change. Distinct payload between them.
        new = mark * n
        return old, new, (0, n, 0, n)
    if profile == "separated":
        i, j = n // 4, n * 3 // 4
        new = old[:i] + mark + old[i+1:j] + mark + old[j+1:]
        return old, new, (i, j+1, i, j+1)
    i = {"start": 0, "middle": n // 2, "end": n - 1}[profile]
    return old, old[:i] + mark + old[i+1:], (i, i+1, i, i+1)


def batch(kind, n, profile, size):
    key = f"{kind}/{n}/{profile}"
    rng = Random(int.from_bytes(sha256(key.encode("ascii")).digest(), "big"))
    pairs, expected = [], []
    for _ in range(size):
        old, new, answer = make_pair(kind, n, profile, rng)
        pairs.append((old, new))
        expected.append(answer)
    return key, tuple(pairs), tuple(expected)


def cases():
    for kind in KINDS:
        for n, size in SIZES:
            for profile in PROFILES:
                if kind == "mixed" and profile in ("identity", "equal"):
                    continue
                yield batch(kind, n, profile, size)
    for kind in ("bytes", "mixed"):
        for profile in ("middle", "insert"):
            yield batch(kind, 1 << 20, profile, 1)


def metadata(items, expected):
    doc_hash = sha256()
    for old, new in items:
        doc_hash.update(bytes([int(old is new)]))
        for raw in (old, new):
            binary = type(raw) is bytes
            doc_hash.update(b"B" if binary else b"T")
            doc_hash.update(len(raw).to_bytes(8, "big"))
            doc_hash.update(raw if binary else raw.encode("utf-32-be", "surrogatepass"))
    return dict(count=len(items), inputs=doc_hash.hexdigest(),
                answers=sha256(ascii(expected).encode("ascii")).hexdigest(),
                units=sum(len(a) + len(b) for a, b in items),
                matched=sum(a + len(old) - b for (old, _), (a, b, _, _) in zip(items, expected)))
