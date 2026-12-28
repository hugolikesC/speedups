"""Check the public interface and compare every reply to separate rules."""

from random import Random

from trial import cases, direct, label, optimized, strong


def reference(kind, data):
    total = state = 0
    if kind == "config":
        quoted = escaped = False
        for c in data:
            if c == ord("\n"):
                quoted = escaped = False
            elif escaped:
                escaped = False
            elif c == ord("\\"):
                escaped = True
            elif c == ord('"'):
                quoted = not quoted
            elif c == ord(",") and not quoted:
                total += 1
        state = int(quoted) + 2 * int(escaped)
    elif kind == "kits":
        for c in data:
            if c == ord("S"):
                state = 1
            elif c == ord("F"):
                state = 2
            elif (state == 1 and c == ord("P")) or (state == 2 and c == ord("B")):
                state = 3
            elif c in b"XC":
                total += int(c == ord("C") and state == 3)
                state = 0
    else:
        for c in data:
            if c in b"LM":
                total += 2 * int(c == ord("M"))
                state = 0
            elif c == ord("H"):
                total += (3, 4, 6, 9)[state]
                state = min(3, state + 1)
    return total, state


def valid(x, depth=0):
    if type(x) is tuple:
        return depth < 12 and all(valid(v, depth + 1) for v in x)
    if type(x) is str:
        return x.isascii()
    if type(x) is int:
        return x.bit_length() <= 256
    return type(x) in (bytes, bool, type(None))


def verify(payload):
    kind, data, changes = payload
    expected = [reference(kind, data)]
    for p, d, new in changes:
        assert 0 <= p <= p + d <= len(data)
        data = data[:p] + new + data[p + d:]
        expected.append(reference(kind, data))
    want = tuple(expected)
    saved = []
    for method in (optimized, strong, direct, optimized):
        actual = method(payload)
        assert valid(actual) and actual == want, (kind, method.__name__)
        saved.append(actual)
    assert all(old == want for old in saved)
    return want


def boundaries():
    assert verify(("kits", b"SPC", ((0, 2, b"PS"),))) == ((1, 0), (0, 0))
    assert verify(("meter", b"HHM", ((1, 1, b"L"),))) == ((9, 0), (5, 0))
    assert verify(("config", b"", ((0, 0, b","), (1, 0, b","), (0, 2, b"")))) == (
        (0, 0), (1, 0), (2, 0), (0, 0))
    for kind in ("config", "kits", "meter"):
        verify((kind, b"", ()))
        verify((kind, bytes(range(256)), (
            (16, 0, b"HH"), (15, 34, b"SPC"), (16, 48, b""), (0, 177, b""),
            (0, 2, b""), (0, 0, b'\\"\n,,,,,HHHSPC'), (3, 0, b""),
        )))
    # Force long propagation twice, then erase and rebuild the stream.
    verify(("config", b"," * 97, ((0, 1, b'"'), (0, 1, b","),
                                  (0, 97, b""), (0, 0, b',,"a,b"'))))


def varied(seed):
    rng = Random(seed)
    for kind, alphabet in (("config", b'a,"\\\n'), ("kits", b"SFPBCX."),
                           ("meter", b"LMHH?")):
        for n in (0, 1, 15, 16, 17, 32, 49, 127):
            data = bytes(rng.choice(alphabet) for _ in range(n))
            changes = []
            for step in range(64):
                p = rng.randrange(n + 1)
                d = rng.randrange(min(n - p, 35) + 1)
                new = bytes(rng.choice(alphabet) for _ in range(rng.randrange(18)))
                changes.append((p, d, new))
                n += len(new) - d
            verify((kind, data, tuple(changes)))


def main():
    names = label()
    assert type(names) is tuple and len(names) == len(set(names)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    boundaries()
    previous = {}
    for seed in (1, 2):
        varied(seed)
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == cases(seed)
        for key, payload in jobs.items():
            assert valid(payload) and previous.get(key) != payload
            result = verify(payload)
            assert max(len(repr(payload)), len(repr(result))) < 2**20
        previous = jobs
    print("All ordered replies, retained values, splice and interface checks passed.")


if __name__ == "__main__":
    main()
