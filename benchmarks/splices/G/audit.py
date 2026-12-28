"""Black-box checks for editable byte summaries. No engine imports."""

import sys
import weakref
from itertools import product, zip_longest
from random import Random


def _require(test, message):
    if not test:
        raise AssertionError(message)


def _box_type(events, watch_hash):
    # Operations on a token leave evidence even if a caller catches an error.
    # Equality still implements the actual value law. Only the verifier uses it.
    def deny(name):
        def forbidden(*args, **kwargs):
            events.append(name)
            raise TypeError("opaque summary")
        return forbidden

    class Token:
        __slots__ = ("payload",)
        __hash__ = deny("hash") if watch_hash else None

        def __init__(self, payload):
            object.__setattr__(self, "payload", payload)

        def __eq__(self, other):
            events.append("comparison")
            return (type(self) is type(other) and
                    object.__getattribute__(self, "payload") == object.__getattribute__(other, "payload"))

        __getattribute__ = deny("attribute access")
        __setattr__ = __delattr__ = deny("mutation")
        __bool__ = deny("truth test")
        __len__ = deny("length")
        __iter__ = __reversed__ = __contains__ = deny("iteration")
        __getitem__ = deny("index")
        __lt__ = __gt__ = __le__ = __ge__ = deny("ordering")
        __add__ = __radd__ = __mul__ = __rmul__ = deny("arithmetic")
        __repr__ = __str__ = __format__ = deny("formatting")
        __bytes__ = __int__ = __index__ = deny("conversion")

    return Token


def _stripes(data):
    if not data:
        return None
    columns = tuple(sum(data[i::17]) for i in range(17))
    return len(data), data[:48], data[-48:], data.count(b"\x00\xff"), columns


def _join_stripes(a, b):
    if a is None:
        return b
    if b is None:
        return a
    n, head, tail, count, sums = a
    m, front, back, extra, other = b
    # A right-hand byte at offset j now belongs in column (j+n) mod 17.
    columns = tuple(sums[i] + other[(i-n) % 17] for i in range(17))
    crossing = int(tail[-1] == 0 and front[0] == 255)
    return n+m, (head+front)[:48], (tail+back)[-48:], count+extra+crossing, columns


def _runs(data):
    if not data:
        return ()
    count = len(data) - data.count(b"\x00")
    if not count:
        return None
    return (data[0], data[-1], count, sum(data),
            data.count(b"\x00\xff"), data.count(b"\xff\x00"))


def _join_runs(a, b):
    if a == ():
        return b
    if b == ():
        return a
    # None is a nonempty zero run, distinct from the empty identity.
    if a is None and b is None:
        return None
    first, last, n, s, up, down = (0,)*6 if a is None else a
    x, y, m, t, more_up, more_down = (0,)*6 if b is None else b
    return (first, y, n+m, s+t, up+more_up+int(last == 0 and x == 255),
            down+more_down+int(last == 255 and x == 0))


def _mirror(data):
    return data[-96:][::-1]


def _join_mirror(a, b):
    return (b+a)[:96]


class _Callback:
    __slots__ = ("fn", "__weakref__")
    __hash__ = None

    def __init__(self, fn):
        self.fn = fn

    def __call__(self, *args):
        return self.fn(*args)

    def __bool__(self):
        return False


class _Domain:
    """Keep a whole-document oracle separate from the two callback instances."""

    def __init__(self, events, scan, merge, *, opaque=True, watch_hash=False):
        self.events = events
        self.raw = scan
        self.combine = merge
        self.token = _box_type(events, watch_hash) if opaque else None

    def wrap(self, value):
        if self.token is None or value is None:
            return value
        return self.token(value)

    def unwrap(self, value):
        if self.token is None:
            if type(value) is bytes:
                return value
        elif value is None:
            return None
        elif type(value) is self.token:
            return object.__getattribute__(value, "payload")
        self.events.append("invalid merge argument")
        raise TypeError("expected a summary from this domain")

    def scan(self, data):
        if type(data) is not bytes:
            self.events.append("scan needs plain bytes")
            raise TypeError("expected bytes")
        return self.wrap(self.raw(data))

    def merge(self, a, b):
        return self.wrap(self.combine(self.unwrap(a), self.unwrap(b)))

    def callbacks(self):
        return _Callback(self.scan), _Callback(self.merge)


def _tour():
    """Every splice of a word of up to two tokens into another such word."""
    half = b"\0"*127 + bytes(range(256))*15 + b"\0"*128
    tokens = (half+b"A"+half, half+b"BCD"+half)
    words = [w for size in range(3) for w in product(tokens, repeat=size)]
    graph = {w: [] for w in words}
    for w in words:
        cuts = [len(b"".join(w[:i])) for i in range(len(w)+1)]
        for i, start in enumerate(cuts):
            for j in range(i, len(cuts)):
                for data in words:
                    dest = w[:i] + data + w[j:]
                    if len(dest) <= 2:
                        graph[w].append((dest, (start, cuts[j], b"".join(data))))
    # Every edge has an inverse and every state can reach the empty word.
    # Hierholzer's algorithm yields one connected circuit of all 97 edits.
    stack = [((), None)]
    reverse = []
    while stack:
        outgoing = graph[stack[-1][0]]
        if outgoing:
            stack.append(outgoing.pop())
        else:
            _, edit = stack.pop()
            if edit is not None:
                reverse.append(edit)
    yield from reversed(reverse)
    base = b"".join(tokens)
    yield 0, 0, base
    for p in (64, 256, 4096, 8191, 8192):
        yield p-1, p-1, b"\xfe"
        yield p-1, p, b""
        yield p-1, p+1, b"\x00!\xff"
        yield p-1, p+2, base[p-1:p+1]
        yield p+1, p+2, b""
        yield p+1, p+1, base[p+1:p+2]


def _resize():
    """Cross both neighbors of each power of two from eight to 131,072."""
    sizes = [1, 2, 3] + [(1 << k) + d for k in range(3, 18) for d in (-1, 0, 1)]
    alphabet = bytes(range(256))
    n = 0
    for i, target in enumerate(sizes + sizes[-2::-1] + [0]):
        smaller = min(n, target)
        p = (0, smaller, smaller//2, smaller//3, 5*smaller//8)[i % 5]
        if target > n:
            offset = (37*i) % 256
            unit = alphabet[offset:] + alphabet[:offset]
            delta = target-n
            yield p, p, (unit * ((delta+255)//256))[:delta]
            if target >= 8 and target & (target-1) == 0:
                yield target//2-1, target//2, bytes([255-i])
        else:
            yield p, p+n-target, b""
        n = target


def _zeros():
    """Distinct changes can leave an entire nonempty document summarized by None."""
    yield 0, 0, b"\xff\xff"
    yield 1, 1, b"\0"*8192
    yield 0, 1, b""
    yield 8192, 8193, b""
    yield 0, 8192, b""
    yield 0, 0, b"\0"*16384
    for delta, p in enumerate((0, 1, 63, 64, 127, 128, 255, 256, 1023, 1024,
                               4095, 4096, 8191, 8192, 16383, 16384), 1):
        end = 16384+delta
        yield p, p, b"\0"*delta
        yield end, end, b"\xff"
        yield p, p, b"\xff\0\x80"
        yield end+3, end+4, b""
        yield p, p+3, b""
        yield p, p+delta, b""
    yield 0, 16384, b""


def _patches(base, seed):
    rng = Random(seed)

    def replacement(length, removed):
        data = rng.randbytes(length)
        # Keep the no-op count independent of accidental random matches.
        if data and data == removed:
            return bytes([data[0] ^ 1]) + data[1:]
        return data

    n = len(base)
    sizes = (1, 0, 17, 63, 128, 257, 1024, 4095)
    # Endpoints 17 bytes apart change places out of view of both summaries.
    # Removing the suffix then exposes the difference in both domains.
    a, b = n-128, n-110
    old = base[a:b]
    yield a, b, old[-1:] + old[1:-1] + old[:1]
    yield n-96, n, b""
    yield n-96, n-96, base[-96:]
    yield a, b, old
    for i in range(2, 32):
        width = sizes[i % 8]
        length = sizes[(5*i + i//8 + 1) % 8]
        start = (0, n-width, rng.randrange(n-width+1), n//2-width//2)[i//8]
        data = replacement(length, base[start:start+width])
        yield start, start+width, data
        yield start, start+length, base[start:start+width]
    yield 0, n, bytes(range(256))*2048
    small = b"\0\xff\x80A\0B"
    yield 0, 524288, small
    for i in range(7):
        for j in range(i, 7):
            data = replacement((3*i+j) % 5, small[i:j])
            yield i, j, data
            yield i, i+len(data), small[i:j]
    yield 0, len(small), b""
    yield 0, 0, b""
    yield 0, 0, base
    yield 0, n, bytes(bytearray(base))
    yield 0, n, b""
    yield 0, 0, base[::-1]


def _immediate():
    if sys.implementation.name != "cpython":
        return False
    from sysconfig import get_config_var
    return get_config_var("Py_GIL_DISABLED") not in (1, "1")


class _Run:
    def __init__(self, make):
        self.make = make
        self.events = []
        self.held = []
        self.immediate = _immediate()
        self.stats = dict(engines=0, edits=0, values=0, held=0, grew=0, shrank=0,
                          unchanged=0, scanned_bytes=0, peak_bytes=0, release_checks=0)

    def clean(self, label):
        if self.events:
            raise AssertionError(f"{label} forbidden operation: {self.events[0]}")

    def call(self, label, fn, *args):
        try:
            result = fn(*args)
        except Exception as exc:
            self.clean(label)
            raise AssertionError(f"{label} raised {type(exc).__name__}") from exc
        self.clean(label)
        return result

    def match(self, label, got, expected):
        self.clean(label)
        ok = type(got) is type(expected) and got == expected
        self.events.clear()  # The verifier just made its own equality comparison.
        _require(ok, f"{label} wrong summary")

    def keep(self, label, got, expected):
        self.match(label, got, expected)
        self.held.append((label, got, expected))

    def finish(self):
        for label, got, expected in self.held:
            self.match(label + " retained", got, expected)
        self.stats["held"] = len(self.held)
        return self.stats


class _Case:
    def __init__(self, run, name, initial, domain, callbacks=None, read_first=True):
        self.run, self.name, self.domain = run, name, domain
        self.doc = bytearray(initial)
        self.index = 0
        if callbacks is None:
            callbacks = domain.callbacks()
        self.refs = tuple(weakref.ref(fn) for fn in callbacks)
        self.engine = run.call(name + " make", run.make, initial, *callbacks)
        run.stats["engines"] += 1
        self.rescan()
        if read_first:
            self.peek(2)

    def rescan(self):
        # Slice assignment is independent of a piece tree or a slicing engine.
        self.expected = self.domain.scan(bytes(self.doc))
        stats = self.run.stats
        stats["scanned_bytes"] += len(self.doc)
        stats["peak_bytes"] = max(stats["peak_bytes"], len(self.doc))

    def peek(self, times=1):
        label = f"{self.name} value after {self.index}"
        for _ in range(times):
            result = self.run.call(label, lambda: self.engine.value())
            self.run.keep(label, result, self.expected)
            self.run.stats["values"] += 1

    def step(self, edit):
        start, stop, data = edit
        _require(type(start) is int and type(stop) is int and type(data) is bytes and
                 0 <= start <= stop <= len(self.doc), "invalid audit edit")
        delta = len(data) - (stop-start)
        stats = self.run.stats
        stats["edits"] += 1
        stats["grew"] += int(delta > 0)
        stats["shrank"] += int(delta < 0)
        stats["unchanged"] += int(delta == 0 and self.doc[start:stop] == data)
        self.index += 1
        self.doc[start:stop] = data
        self.rescan()
        label = f"{self.name} replace {self.index} [{start},{stop}) with {len(data)} bytes"
        result = self.run.call(label, lambda: self.engine.replace(start, stop, data))
        self.run.keep(label, result, self.expected)
        # Consecutive replacements must work even without intervening value calls.
        if self.index % 17 not in (5, 6, 7):
            self.peek(1 + int(self.index % 7 == 0))

    def close(self, last_owner=True):
        self.peek(2)
        self.engine = None
        self.run.clean(self.name + " release")
        if last_owner and self.run.immediate:
            _require(all(ref() is None for ref in self.refs), self.name + " retained a callback")
            self.run.stats["release_checks"] += 1


def _interleaved(run):
    stripes = _Domain(run.events, _stripes, _join_stripes)
    runs = _Domain(run.events, _runs, _join_runs, watch_hash=True)
    shared = stripes.callbacks()
    a = _Case(run, "tour", b"", stripes, shared)
    b = _Case(run, "resize", b"", stripes, shared)
    del shared
    c = _Case(run, "zero", b"", runs)
    for i, edits in enumerate(zip_longest(_tour(), _resize(), _zeros())):
        for case, edit in zip((a, b, c), edits):
            if edit is not None:
                case.step(edit)
            elif case.engine is not None:
                # The resize stream ends before the tour using the same pair.
                case.close(last_owner=case is not b)
        if i % 11 == 0:
            a.peek()
    a.close()


def _binary(run):
    base = bytes(range(256))*64 + b"\x80"
    stripes = _Domain(run.events, _stripes, _join_stripes)
    mirror = _Domain(run.events, _mirror, _join_mirror, opaque=False)
    a = _Case(run, "binary", base, stripes)
    b = _Case(run, "mirror", base, mirror, read_first=False)
    for i, (left, right) in enumerate(zip(_patches(base, 1), _patches(base, 2), strict=True)):
        a.step(left)
        b.step(right)
        if i % 9 == 0:
            a.peek()
            b.peek()
    a.close()
    b.peek()
    b.close()


def exercise(make) -> dict[str, int]:
    """Exercise a general make(initial, scan, merge) factory or raise AssertionError."""
    run = _Run(make)
    _interleaved(run)
    _binary(run)
    return run.finish()
