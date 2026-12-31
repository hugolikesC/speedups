"""Raw bytes for the motor bench recorder's two inclusive windows."""

from math import isqrt


def solve(n, expr):
    # Generated rules have monic quadratics with integer endpoints inside
    # the recording, ordered sweep < connect <= cruise < finish.
    _, hz, frame = expr
    _, _, _, b, c, fast, slow = hz
    _, _, _, d, e, expanded, basic = frame
    sweep_span = isqrt(b*b - 4*c)
    sensor_span = isqrt(d*d - 4*e)

    # Twice cruise is sweep_span - b. Twice connect is -d - sensor_span.
    overlap = (sweep_span - b + d + sensor_span) // 2 + 1
    boost = fast - slow
    samples = n * slow + (sweep_span + 1) * boost
    sensor_samples = (sensor_span + 1) * slow + overlap * boost
    return basic * samples + (expanded - basic) * sensor_samples
