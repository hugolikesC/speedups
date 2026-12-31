"""Correct file boundaries for a recorder with a fixed clock drift."""

from random import Random


NAMES = ("period_ms", "drift_ms", "raw_end_ms", "offset_ms", "start_ms",
         "end_ms", "shift_sum_ms", "file_count")

SOURCE = """raw_end_ms += period_ms
offset_ms += drift_ms
start_ms, end_ms = end_ms, raw_end_ms - offset_ms
shift_sum_ms += end_ms - raw_end_ms
file_count += 1"""


def generate(seed):
    rng = Random(seed)
    period_ms = rng.choice((30_000, 60_000, 120_000, 180_000, 300_000))
    limit = period_ms // 30_000
    drift_ms = rng.randint(-limit, limit)
    initial_offset = rng.randint(-5000, 5000)
    file_count = rng.randint(0, 900_000 // period_ms)

    raw_end_ms = file_count * period_ms
    offset_ms = initial_offset + file_count * drift_ms
    end_ms = raw_end_ms - offset_ms
    start_ms = end_ms - (period_ms - drift_ms) if file_count else end_ms
    shift_sum_ms = -file_count * initial_offset - drift_ms * file_count * (file_count + 1) // 2
    return (period_ms, drift_ms, raw_end_ms, offset_ms, start_ms,
            end_ms, shift_sum_ms, file_count)


def direct(state, ticks):
    period_ms, drift_ms, raw_end_ms, offset_ms, start_ms, end_ms, shift_sum_ms, file_count = state
    for _ in range(ticks):
        raw_end_ms += period_ms
        offset_ms += drift_ms
        start_ms, end_ms = end_ms, raw_end_ms - offset_ms
        shift_sum_ms += end_ms - raw_end_ms
        file_count += 1
    return (period_ms, drift_ms, raw_end_ms, offset_ms, start_ms,
            end_ms, shift_sum_ms, file_count)
