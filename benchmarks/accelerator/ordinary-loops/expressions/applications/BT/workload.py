"""Measure how much space a logger uses while uploading snapshots.

Each new sample triggers a snapshot with one header and all samples so far.
The receiver acknowledges it after a fixed delay shorter than one sample
period. At most one snapshot is waiting in the upload buffer at a time.
Count the bytes held at the end of each millisecond for n milliseconds.
The result is in byte-milliseconds.

Both clocks start with a phase between 0 and 999, with the capture clock
ahead. Each gains rate units per millisecond and emits an event per 1000
units. The positive rate is the number of samples per second.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    rate = rng.randint(2, 25)
    delay_ms = rng.randint(1, 999 // rate)
    lead = delay_ms * rate
    ack_phase = rng.randrange(1000 - lead)
    capture_phase = ack_phase + lead
    header_bytes = rng.choice((24, 32, 48, 64))
    sample_bytes = rng.choice((4, 8, 12, 16, 24))
    return n, rate, capture_phase, ack_phase, header_bytes, sample_bytes


def total(n, rate, capture_phase, ack_phase, header_bytes, sample_bytes):
    return sum(
        header_bytes + sample_bytes * ((rate * (tick + 1) + capture_phase) // 1000)
        for tick in range(n)
        if (rate * (tick + 1) + capture_phase) // 1000
        > (rate * (tick + 1) + ack_phase) // 1000
    )


def check(n, rate, capture_phase, ack_phase, header_bytes, sample_bytes):
    # Find the first and last occupied milliseconds for each snapshot.
    usage = 0
    sample = 1
    while True:
        threshold = sample * 1000
        captured = (threshold - capture_phase + rate - 1) // rate
        if captured > n:
            return usage
        confirmed = (threshold - ack_phase + rate - 1) // rate
        last = min(n, confirmed - 1)
        usage += (last - captured + 1) * (header_bytes + sample_bytes * sample)
        sample += 1
