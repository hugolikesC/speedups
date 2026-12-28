"""Additional differential checks for reuse, including the unmetered path."""

from experiment import Meter, bundle, direct, reuse


def check():
    # Return the payload itself to expose any false hit, even at equal length.
    plain = bytes
    meter = Meter()
    run = reuse(plain, meter)
    other = reuse(lambda s: len(s) - s.count(0))
    saved = []
    for n in (0, 1, 63, 64, 65, 66, 127, 128, 8191, 8192, 8193):
        # Identical starts in different buffers and differences after the probes.
        for i in (0, 1, 2, 1, 1, 0):
            source = bytes(n) if n == 0 else bytes(n - 1) + bytes([i])
            spans = [(0, n), (0, n), (n, n), (0, 0)]
            answer = run(source, spans)
            expected = direct(plain, source, spans)
            assert answer == expected
            assert other(source, spans) == [int(n > 0 and i > 0)] * 2 + [0, 0]
            saved.append((answer, expected))
    assert run(b"", []) == []
    assert meter.checks and meter.same_position and meter.evicted
    del run, other
    assert all(a == b for a, b in saved)

    # Fill both banks, age out protected keys, then revisit old coordinates.
    records = [bytes([i]) * 65 for i in range(96)]
    warm = [i for i in range(64) for _ in range(2)]
    scan = [j for i in range(64, 95) for j in (i, 63)]
    buf, spans = bundle(records, warm + scan + list(range(96)))
    meter = Meter()
    run = reuse(plain, meter)
    assert run(buf, spans) == direct(plain, buf, spans)
    assert meter.promoted >= 64 and meter.evicted >= 33
    assert meter.peak_bytes == 62 * 65

    # Overlapping windows, nested ranges and a single-use span iterator.
    buf = bytes(range(256)) * 3
    spans = [(i, i + width) for width in (63, 64, 65, 89, 131, 233)
             for i in (0, 0, 1, 256, 512, 3, 4, 260, 13)]
    assert run(buf, iter(spans)) == direct(plain, buf, spans)
    print("OK")


if __name__ == "__main__":
    check()
