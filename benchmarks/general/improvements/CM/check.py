"""Bounded checks for complete replies, exact types and span coverage."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from improved import improved, _spans


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(got, expected):
    if type(got) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(got) == len(expected) and all(
            exact(a, b) for a, b in zip(got, expected)
        )
    return got == expected


def long_words():
    pulse = b'\x01' * 5 + bytes(i.bit_count() & 1 for i in range(87)) + b'\0' * 5
    loads = bytes(1 + (i * 17 + i // 4 + i * i // 7) % 31 for i in range(96)) + b' '
    shades = bytes((53 * i + 17) % 256 for i in range(96))
    plane = shades + bytes((-sum(shades) % 256,))
    for kind, state, word in (('relay', (0, False), pulse), ('pack', 32, loads),
                              ('raster', 207, plane)):
        yield 'long-' + kind, (kind, state, word * 64)


def edges():
    for level in range(6):
        for active in (True, False):
            for word in (b'', b'\0', b'\1', b'\1\0', b'\0\1\1', b'\0' * 6 + b'\1' * 5):
                yield 'relay-level', ('relay', (level, active), word * 131)
    for used in range(33):
        for word in (b'', b'\x01', b'\x20', bytes((6, 3, 5, 7, 4)),
                     bytes((31, 2, 1, 16, 16, 32, 4))):
            yield 'pack-entry', ('pack', used, word * (129 + used))
    for count in (127, 128, 129, 159, 160, 161, 255, 256, 257, 1023, 1024, 1025):
        yield 'final-full-carton', ('pack', 0, b'\1' * count)
    for weight in range(1, 33):
        for initial in (32 - weight, 33 - weight):
            yield 'exact-fit', ('pack', initial, bytes([weight]) * 321)
            word = bytes((weight, 33 - weight, 1, 31, 2))
            stream = word * 44 + b'\x10' + word[1:] * 94 + b'\x20'
            yield 'multiple-packs', ('pack', initial, stream)
    for shade in range(256):
        yield 'flat', ('raster', 255, bytes((shade,)) * (513 + shade % 7))
    for n in (0, 1, 31, 32, 33, 127, 128, 255, 256, 257, 65535, 65536, 131071):
        pixels = bytes((37 * i + i // 256) % 256 for i in range(n))
        yield 'prefix-limit', ('raster', 255, pixels)
    for p in (3, 7, 17, 33, 63, 64, 65, 137, 255, 256, 257, 1024, 1025):
        word = bytes((29 * i + i // 256) % 256 for i in range(p))
        for skip in (1, 31, 191, 192, 193):
            data = b'\xff' * skip + word * (3 + 512 // p) + word[:-1] + b'\x81'
            yield 'shifted-tail', ('raster', skip % 256, data)
    # A true return after 256 words exceeds one packed digit buffer.
    word = bytes(range(256)) + b'\x01'
    yield 'wide-cycle', ('raster', 239, word * 259)
    # Partial-word overlap between a repeated header and a changed body.
    header = bytes(range(64))
    data = b''.join(header + bytes([i]) + bytes(range(65, 192)) for i in range(32))
    yield 'false-anchors', ('raster', 9, data)
    # Larger than the local period search, with misleading shorter matches.
    frame = bytes((37 * i + i // 256) % 256 for i in range(2048))
    yield 'wide-frame', ('raster', 227, frame * 6)
    frame = bytes((37 * i + i // 256) % 256 for i in range(16384))
    yield 'anchor-limit', ('raster', 201, frame * 2 + frame[:777] + b'\0')
    # Eleven recurring aligned blocks, each restoring the carry. Different
    # step sizes visit every block with different successors each round.
    bank = []
    for step in range(1, 12):
        body = bytes((step * i + i * i // 16) % 256 for i in range(127))
        bank.append(body + bytes((-sum(body) % 256,)))
    blocks = (bank[i * step % 11] for step in range(1, 10) for i in range(11))
    yield 'block-bank', ('raster', 227, b''.join(blocks))
    for p in (7, 23, 43, 67, 131, 263):
        # Relatively light items make long sequences between closures.
        word = bytes(1 + (i * i // 7 + 13 * i) % 5 for i in range(p))
        for repeat in (3, 7, 17, 36):
            yield 'pack-tail', ('pack', 31, b'\x12\x10' + word * repeat + b'\x03')


def diagnostics(name, job, trial, rival, expected):
    kind, state, data = job
    # Count bytes passed into the existing application kernels. Other work,
    # including the period searches, output writes and sums, is separate.
    run = trial._kernel(kind)
    visits = []

    def observe(before, block):
        visits.append(len(block))
        return run(before, block)

    counts = []
    for method in (trial._blocks, trial._jump):
        visits.clear()
        assert exact(method(observe, state, data), expected)
        counts.append(sum(visits))
    old = sum(len(w) for w, _ in rival._runs(data))
    new = sum(len(w) for w, _ in _spans(data))
    print(name, len(data), *counts, old, new, len(expected[2]))


def main(trial_path, rival_path):
    trial = load('trial_reference', trial_path)
    rival = load('independent_reference', rival_path)
    methods = trial.strong, trial.optimized, rival.competitor, improved
    saved = []
    failures = []
    jobs = []
    for seed in (1, 2):
        jobs.extend((f'{seed}-{name}', job) for name, job in trial.cases(seed).items())
    jobs.extend(long_words())
    jobs.extend(edges())
    print('job input block_kernel jump_kernel rival_words new_words output')
    for index, (name, job) in enumerate(jobs):
        data = job[2]
        expected = trial.direct(job)
        for fn in methods:
            try:
                actual = fn(job)
                if not exact(actual, expected):
                    failures.append((index, name, fn.__name__, 'reply or type'))
                elif fn is improved:
                    saved.append((actual, expected))
            except Exception as error:
                failures.append((index, name, fn.__name__, repr(error)))
        spans = tuple(_spans(data))
        assert all(type(w) is bytes and w and type(c) is int and c >= 1 for w, c in spans)
        assert b''.join(w * c for w, c in spans) == data
        if name.startswith('long-'):
            assert spans == ((data[:97], 64),)
            assert exact(trial.direct((job[0], job[1], data[:97]))[0], job[1])
        if index < 11 or name in ('false-anchors', 'wide-frame', 'wide-cycle', 'block-bank'):
            diagnostics(name, job, trial, rival, expected)
    for actual, expected in saved:
        assert exact(actual, expected)
    print('cases', len(jobs), 'input bytes', sum(len(job[2]) for _, job in jobs),
          'failures', len(failures))
    if failures:
        for failure in failures:
            print(failure)
        raise AssertionError('differential check failed')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('expected trial.py and competitor.py')
    main(*sys.argv[1:])
