"""Run beside trial.py for independent full-result and discovery checks."""

from random import Random

from trial import _cached, _copies, _jump, _machine, cases, direct, label, optimized, strong


def reference(payload):
    tag, state, data = payload
    answer = bytearray()
    if tag == "export":
        total = 0
        for c in data:
            if c == 34:
                state = 1 - state
            if c == 44 and not state:
                total += 1
                c = 9
            answer.append(c)
    elif tag == "frames":
        for size in data:
            if size > 255 - state:
                answer.append(state)
                state = 0
            state += size
        total = 255 * len(answer) - sum(answer)
    else:
        mass = state
        previous = 0
        for tone in data:
            mass += tone
            level = mass // 255
            answer.append((level - previous) * 255)
            previous = level
        total, state = divmod(mass, 255)
    return state, total, bytes(answer)


def verify(payload):
    expected = reference(payload)
    for method in (direct, strong, optimized):
        actual = method(payload)
        assert type(actual) is tuple and tuple(map(type, actual)) == (int, int, bytes)
        assert actual == expected, (method.__name__, payload[:2], len(payload[2]))
        assert max(abs(x).bit_length() for x in actual[:2]) <= 256
        assert len(repr(actual)) < 1 << 20
    return expected


def coverage(method, payload, expected):
    tag, state, data = payload
    run = _machine(tag)
    sizes = []

    def record(chunk, incoming):
        sizes.append(len(chunk))
        return run(chunk, incoming)

    assert method(record, data, state) == expected
    assert sum(sizes) <= len(data)
    return len(sizes), sum(sizes)


def fixtures():
    names = label()
    assert type(names) is tuple and len(set(names)) == len(names) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    saved = []
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and tuple(batch) == ("first", "second", "third", "adverse")
        assert batch == cases(seed)
        for key, payload in batch.items():
            assert type(payload) is tuple and tuple(map(type, payload)) == (str, int, bytes)
            assert payload[0].isascii() and payload[1].bit_length() <= 256
            assert len(repr(payload)) < 1 << 20
            expected = verify(payload)
            saved.append((optimized(payload), expected))
            print(seed, key, len(payload[2]), coverage(_cached, payload, expected),
                  coverage(_jump, payload, expected), len(expected[2]))
    assert all(x != y for x, y in zip(cases(1).values(), cases(2).values()))
    assert all(answer == expected for answer, expected in saved)


def boundaries():
    # A mismatch anywhere in the next word must exclude the entire word.
    for width in (1, 2, 7, 16, 31, 127, 128, 129, 255, 256):
        word = bytes(range(width))
        minimum = max(2, (127 + width) // width) + 1
        for copies in (minimum - 1, minimum, minimum + 1, minimum * 3 + 1):
            for defect in (0, width // 2, width - 1):
                bad = bytearray(word)
                bad[defect] ^= 1
                data = b"pfx" + word * copies + bad + word * minimum
                got = _copies(data, memoryview(data), 3, width)
                assert got == (copies if copies >= minimum else 0)

    for seed in (1, 2):
        rng = Random(seed)

        def noise(n):
            return bytes(int(rng.random() * 256) for _ in range(n))

        for tag, state in (("export", 1), ("frames", 255), ("screen", 254)):
            for n in (0, 1, 11, 12, 127, 128, 129, 255, 256, 257, 4097):
                verify((tag, state, noise(n)))
            for offset in (0, 1, 15, 127, 128):
                for width in (1, 8, 13, 32, 97, 256, 257):
                    word = noise(width)
                    data = noise(offset) + word * (1792 // width) + noise(333) + word * 3
                    verify((tag, state, data))
            verify((tag, state, (b"a" * 12 + b"b" * 12 + noise(104)) * 24))

    verify(("export", 0, (b'"a,b,c,' * 501) + b',X,""Y"'))
    verify(("export", 1, (b',' * 127 + b'""x,"') * 53))
    assert verify(("frames", 7, b"\x1e" * 1301)) == (
        150, 2423, bytes([247]) + bytes([240]) * 161)
    verify(("frames", 250, bytes([60, 0, 17, 255, 20]) * 513))
    switched = ("screen", 1, b"\x55" * 2003 + b"\x01" * 2301 + b"\xaa" * 2004)
    assert coverage(_jump, switched, verify(switched))[1] < 3500
    for n in (127, 128, 129, 1301):
        for tone in (15, 17):
            verify(("screen", 0, bytes([tone]) * n))


if __name__ == "__main__":
    print("seed case input (cached_calls, bytes) (jump_calls, bytes) output")
    fixtures()
    boundaries()
    print("Full outputs and discovery boundaries passed.")
