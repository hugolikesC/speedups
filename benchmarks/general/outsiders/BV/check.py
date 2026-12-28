"""Run python3 -B check.py PATH_TO_TRIAL_PY."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from workloads import cases, label, special


def reference(payload):
    # Track each slot's occupant in forward order, restarting on each version.
    _, (source, pairs), program, edits = payload
    current = list(program)

    def replay():
        occupants = list(range(256))
        for code in current:
            left, right = pairs[code]
            occupants[left], occupants[right] = occupants[right], occupants[left]
        positions = [0] * 256
        for pos, origin in enumerate(occupants):
            positions[origin] = pos
        return bytes(positions[x] for x in source)

    history = [replay()]
    for at, code in edits:
        current[at] = code
        history.append(replay())
    return tuple(history)


def verify(subject, payload, saved):
    tag, context, program, edits = payload
    source, pairs = context
    assert type(payload) is type(context) is type(edits) is type(pairs) is tuple
    assert type(tag) is str and tag == 'sprite'
    assert type(source) is type(program) is bytes and program
    assert all(type(p) is bytes and len(p) == 2 for p in pairs)
    assert max(program) < len(pairs)
    for edit in edits:
        at, code = edit
        assert type(edit) is tuple and type(at) is type(code) is int
        assert 0 <= at < len(program) and 0 <= code < len(pairs)
    expected = reference(payload)
    assert max(len(repr(payload)), len(repr(expected))) < 1024 * 1024
    for implementation in (special, subject.direct, subject.strong, subject.optimized):
        result = implementation(payload)
        assert type(result) is tuple and len(result) == 1 + len(edits)
        assert all(type(item) is bytes for item in result)
        assert result == expected, implementation.__name__
        saved.append((result, expected))


def main(path):
    spec = spec_from_file_location('subject', path)
    subject = module_from_spec(spec)
    spec.loader.exec_module(subject)
    labels = label()
    assert type(labels) is tuple and len(labels) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and tuple(batch) == ('ordinary', 'adverse')
        assert batch == cases(seed)
        for key, payload in batch.items():
            verify(subject, payload, saved)
            assert payload != cases(3 - seed)[key]
        assert batch == cases(seed)

    # Overlapping exchanges, reversed encodings, no-ops and repeated positions.
    pairs = (bytes((0, 255)), bytes((255, 3)), bytes((3, 0)), bytes((255, 0)))
    source = bytes((0, 3, 255, 7, 7, 3))
    verify(subject, ('sprite', (source, pairs), bytes([0]), ()), saved)
    verify(subject, ('sprite', (source, pairs), bytes([0]),
                     ((0, 3), (0, 3), (0, 1), (0, 2))), saved)
    for length in (2, 8, 9, 15, 16, 17, 33):
        program = bytes(i % 3 for i in range(length))
        edits = ((length - 1, 1), (0, 2), (length // 2, 0), (0, 0),
                 (length - 1, 2), (length - 1, 0), (1, 3))
        verify(subject, ('sprite', (source, pairs), program, edits), saved)

    full = tuple(bytes((x, (x + 1) % 256)) for x in range(256))
    verify(subject, ('sprite', (bytes(range(256)), full), bytes(range(256)),
                     ((128, 255), (255, 0), (0, 255), (87, 87))), saved)
    assert all(result == expected for result, expected in saved)
    print('OK', len(saved) // 4, 'jobs across four implementations')


if __name__ == '__main__':
    main(sys.argv[1])
