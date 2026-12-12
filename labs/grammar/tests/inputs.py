"""Regression checks for byte payload semantics and integer cache limits."""

if __package__ and "." in __package__:
    from .. import archive, frontcode, histogram, phrases, prefix
    from ..matcher import Matcher
    from ..matcher_sync import Literal, SharedLiterals
else:
    import archive, frontcode, histogram, phrases, prefix
    from matcher import Matcher
    from matcher_sync import Literal, SharedLiterals


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def rejects(error, call):
    try:
        call()
    except error:
        return
    raise AssertionError("expected " + error.__name__)


class Fold(bytes):
    """Two different payloads can compare equal in a caller's application."""

    def __eq__(self, other):
        return isinstance(other, bytes) and self.lower() == other.lower()

    def __hash__(self):
        return hash(self.lower())


class Tagged(bytes):
    """Only the underlying bytes have meaning for an exact byte archive."""

    def unexpected(self, *args, **kwargs):
        raise AssertionError("called subclass hook")

    __hash__ = __iter__ = __bytes__ = __buffer__ = __len__ = unexpected
    __eq__ = __bool__ = __getitem__ = splitlines = find = count = unexpected


def check_payloads():
    x, y = Fold(b"A"), Fold(b"a")
    m = Matcher([b"A"])
    cached = SharedLiterals(m, minimum=1)
    require(cached.step(0, x) == (1, 1) and cached.step(0, y) == (0, 0), "literal keys")
    require(Matcher([x, y]).count(b"A") == 1, "distinct words")
    blob = phrases.encode_parts([[x], [y]])
    require(list(phrases.Archive(blob)) == [b"A", b"a"], "distinct literals")

    rows = [b"A", b"a", b"aa\0\n", b"a", b"", b"ab" * 80]
    wrapped = list(map(Tagged, rows))
    for pack, decode in (
        (prefix.encode, prefix.Archive),
        (frontcode.encode, frontcode.Archive),
        (lambda r: frontcode.encode(r, reverse=True), frontcode.Archive),
        (phrases.encode, phrases.Archive),
        (lambda r: phrases.encode(r, width=3), phrases.Archive),
        (lambda r: phrases.encode_shared(r, minimum=1), phrases.Archive),
        (lambda r: phrases.encode_parts([[s] for s in r]), phrases.Archive),
        (lambda r: phrases.encode_runs([[(s, 1)] for s in r]), phrases.Archive),
    ):
        blob = pack(wrapped)
        require(blob == pack(rows), "wire representation")
        require(list(decode(Tagged(blob))) == rows, "codec reader")
        require(list(archive.decode(Tagged(blob))) == rows, "dispatch")
        require(all(type(s) is Tagged for s in wrapped), "input mutation")

    tree = prefix.Archive(prefix.encode(wrapped))
    for query in (tree.lookup, tree.starts, tree.contains):
        for s in rows:
            require(query(Tagged(s)) == query(s), "radix key")
    for policy in ("lines", "file", "3"):
        require(archive.split(Tagged(rows[2]), policy) == archive.split(rows[2], policy),
                "record split")

    words = [b"a", b"aba", b"b", b"aba"]
    data = b"ab" * 256
    m = Matcher(map(Tagged, words))
    require(all(type(w) is bytes for w in m.patterns), "stored word types")
    ref = Matcher(words)
    state = ref.step(0, b"a")[0]
    require(m.count(Tagged(data)) == ref.count(data), "aggregate")
    require(m.step(state, Tagged(data)) == ref.step(state, data), "incoming state")
    require(m.repeat(state, Tagged(data), 3) == ref.repeat(state, data, 3), "repeat")
    require(list(m.finditer(Tagged(data))) == list(ref.finditer(data)), "hits")
    require(list(m.find_from(state, Tagged(data))) == list(ref.find_from(state, data)), "split")
    require(histogram.counts(iter(wrapped), m) == histogram.counts(rows, ref), "histogram")
    for literal in (Literal(m, Tagged(data)), Literal(m, data)):
        require(literal.step(state) == ref.step(state, data), "literal summary")
    cache = SharedLiterals(m)
    require(cache.step(state, Tagged(data)) == cache.step(state, data) == ref.step(state, data),
            "literal cache")
    require(cache.hits == 1, "cache reuse")
    rejects(ValueError, lambda: Matcher([Tagged(b""), None]))
    for bad in (None, bytearray(b"a"), memoryview(b"a"), 1):
        rejects(TypeError, lambda: m.count(bad))
        rejects(TypeError, lambda: Matcher([bad]))
        rejects(TypeError, lambda: phrases.encode_runs([[(bad, 0)]]))


def check_limits():
    class One:
        def __index__(self):
            return 1

    for populated in (False, True):
        a = phrases.Archive(phrases.encode([b"A", b"A"] if populated else []))
        m = Matcher([b"A"] if populated else [])
        for operation in (a.count, a.counts, a.profile,
                          lambda m, **kw: histogram.counts(a, m, **kw),
                          lambda m, **kw: histogram.profile(a, m, **kw)):
            for invalid in (True, 0.01, 1.0, float("nan"), "1"):
                rejects(TypeError, lambda: operation(m, max_entries=invalid))
            rejects(ValueError, lambda: operation(m, max_entries=-1))
            require(operation(m, max_entries=One()) == operation(m), "index protocol")
            if populated:
                rejects(MemoryError, lambda: operation(m, max_entries=0))
            else:
                require(operation(m, max_entries=0) == operation(m), "empty archive")


def run():
    check_payloads()
    check_limits()
    print("byte subclasses and cache limits passed")


if __name__ == "__main__":
    run()
