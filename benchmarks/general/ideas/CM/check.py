"""Differential and boundary checks for the byte transducer experiment."""

from itertools import product

from experiment import (FRAME, LIMIT, OUTPUT_BYTES, Work, _emit, _match,
                        direct, examples, jump, line_endings, pack, switch)


def check(step, state, data):
    pieces, total = [], 0
    control = state
    for byte in data:
        control, delta, piece = step(control, byte)
        pieces.append(piece)
        total += delta
    expected = control, total, b''.join(pieces)
    ordinary, base = direct(step, state, data)
    calls = emitted = 0

    def audited(ctrl, byte):
        nonlocal calls, emitted
        nxt, delta, fragment = step(ctrl, byte)
        calls += 1
        emitted += len(fragment)
        return nxt, delta, fragment

    accelerated, work = jump(audited, state, data)
    assert accelerated == ordinary == expected
    assert work.calls == calls <= base.calls == len(data)
    assert work.replay + emitted == len(expected[2])
    assert work.jumps <= work.cycles <= work.hits <= work.probes <= len(data) // FRAME
    assert work.hits <= work.saves <= work.trials <= LIMIT * work.hits
    assert len(data) - calls <= work.span
    return work


def boundaries():
    for width in (1, 2, 3, 7, 13, 16, 49, 128, 255, 256):
        unit = bytes(range(width))
        for copies in (0, 1, 2, 3, 7, 15, 31, 65, 1025 // width):
            end = 1 + width * (copies + 1)
            for tail in (b'', unit[:-1], unit[:-1] + b'\x00' if width > 1 else b'!'):
                data = b'!' + unit * (copies + 1) + tail
                assert _match(data, 1, 1 + width, Work()) == end
    for width in (0, 1, 123, OUTPUT_BYTES, OUTPUT_BYTES + 1):
        for copies in (1, 2, 67):
            out, work = bytearray(b'prefix' + b'z' * width), Work()
            _emit(out, 6, copies, work)
            assert out == b'prefix' + b'z' * (width * (copies + 1))
            assert work.replay == width * copies


def main():
    boundaries()
    for _, step, initial, data in examples():
        check(step, initial, data)
    for n in (0, 1, 15, 16, 31, 32, 255, 256, 257, 1023, 1024, 1025):
        check(line_endings, True, (b'\n\r\n' * 342)[:n])
        check(switch, (1, True), b'\0' * n)
        check(pack, 12, b'\x02' * n)

    # All two-state binary transition tables, including transient prefixes.
    for table in product(range(2), repeat=4):
        def rule(q, x):
            return table[2*q + x], q - 2*x, b'' if q == x else bytes((x, q))
        for width in range(1, 5):
            for motif in product(range(2), repeat=width):
                data = bytes(motif) * (264 // width) + b'\1\0\0' + b'\1' * 267
                check(rule, 0, data)

    # A plausible seed and a real control recurrence, followed by a mismatch.
    def rotate(q, x):
        return (q + 1) % 5, -x, bytes((x,))
    rejected = check(rotate, 0, b'ab' * 9 + bytes(range(238)))
    assert rejected.cycles == 1 and rejected.jumps == 0
    print('All transducer checks passed.')


if __name__ == '__main__':
    main()
