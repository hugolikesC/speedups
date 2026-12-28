"""Differential checks using a field-by-field decoder and fresh edit histories."""
from random import Random

import trial


def _shape(value, depth=0):
    if type(value) is tuple:
        assert depth < 12
        for item in value:
            _shape(item, depth + 1)
    elif type(value) is str:
        assert value.isascii()
    elif type(value) is int:
        assert value.bit_length() <= 256
    else:
        assert type(value) in (bool, bytes) or value is None


def _equal(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            _equal(a, b)
    else:
        assert actual == expected, (actual, expected)


def _row(tag, option, raw):
    if tag == "departures":
        line, minute = raw[0] * 256 + raw[1], raw[2] * 256 + raw[3]
        hour, minute = divmod((minute + option) % 1440, 60)
        sign = f"{hour:02}:{minute:02}  R{line:03}  Bay {raw[4]}"
        return sign + "  late" if raw[5] else sign
    words = [int.from_bytes(raw[i:i + 2], "big", signed=tag == "signal")
             for i in range(0, len(raw), 2)]
    if tag == "cartons":
        w, d, h, weight = words
        quotient, rest = divmod(option * w * d * h, 1000000)
        return max(weight, quotient + (rest != 0))
    corrected = sorted(x - option for x in words)
    return corrected[0], corrected[-1]


def _verify(payload):
    tag, frames = payload
    size = {"departures": 6, "cartons": 8, "signal": 16}[tag]
    expected = tuple(tuple(_row(tag, option, data[i:i + size])
                           for i in range(0, len(data), size))
                     for option, data in frames)
    answers = [fn(payload) for fn in (trial.optimized, trial.direct, trial.strong)]
    for result in answers:
        _equal(result, expected)
    return expected


def _counts(payload, blocks, expected):
    # Count actual decoded records and rule executions outside the public path.
    tag, frames = payload
    layout, rule = trial._spec(tag)

    class Reader:
        size = layout.size
        rows = calls = 0

        def iter_unpack(self, raw):
            self.rows += len(raw) // self.size
            return layout.iter_unpack(raw)

    reader = Reader()

    def counted(option):
        convert = rule(option)

        def step(*fields):
            reader.calls += 1
            return convert(*fields)

        return step

    _equal(trial._memo(frames, reader, counted, blocks), expected)
    return reader.rows, reader.calls


def _extra(seed):
    rng = Random(seed)
    for tag, size in (("departures", 6), ("cartons", 8), ("signal", 16)):
        _verify((tag, ()))
        frames = [(0, b"")]
        for n in (1, 31, 32, 33, 63, 64, 65, 97, 128, 131):
            data = rng.randbytes(n * size)
            # A duplicate of the old tail at the very front can fool a
            # negative offset probe. Remove it, then change only the option.
            frames.extend(((1, data), (1, data[-32 * size:] + data),
                           (1, data), (91, data), (1, bytes(bytearray(data)))))
            for i in (0, min(n, 32), n):
                start = i * size
                patch = rng.randbytes(size * 3)
                frames.extend(((1, data[:start] + patch + data[start:]), (1, data)))
        for _ in range(40):
            n = len(data) // size
            a = rng.randrange(n + 1)
            b = min(n, a + rng.randrange(8))
            patch = rng.randbytes(size * rng.randrange(8))
            data = data[:a * size] + patch + data[b * size:]
            frames.append((rng.choice((1, 91)), data))
        frames.extend(((1, b""), (1, b"\xff" * (size * 67)), (1, b"")))
        _verify((tag, tuple(frames)))


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    earlier = {}
    for seed in (1, 2):
        examples = trial.cases(seed)
        assert type(examples) is dict and tuple(examples) == ("first", "second", "third", "adverse")
        for name, payload in examples.items():
            assert earlier.get(name) != payload
            _shape(payload)
            answers = _verify(payload)
            _shape(answers)
            assert max(len(repr(payload)), len(repr(answers))) < 2**20
            rows, calls = _counts(payload, False, answers)
            reduced, other_calls = _counts(payload, True, answers)
            assert calls == other_calls and reduced <= rows
            print(f"seed {seed} {name} | decoded rows {rows} / {reduced} | rule calls {calls}")
        assert examples == trial.cases(seed)
        earlier = examples
        _extra(seed)
    print("OK")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
