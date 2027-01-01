"""Sum octal counter readout time one wheel at a time."""


def total(n, engage_ms, pulse_ms):
    """Count engagements and notch pulses over the readings 0 through n-1."""
    engagements = pulses = 0
    place = 1
    blocks = n
    while place < n:
        # This wheel first engages at its place value. It stays active
        # even on an internal zero. For n <= 1 no wheel engages.
        engagements += n - place

        # Each digit lasts 'place' readings. Eight complete digit blocks
        # contribute (0 + ... + 7) * place pulses. Leading zeros add none.
        # The remaining full blocks show 0 through digit-1. A partial
        # block shows digit for n modulo place readings. The mask gives that remainder.
        cycles, digit = divmod(blocks, 8)
        tail = n & (place - 1)
        pulses += (28 * cycles + digit * (digit - 1) // 2) * place + digit * tail

        # The next wheel changes once per cycle of the current one.
        blocks = cycles
        place *= 8
    return engagements * engage_ms + pulses * pulse_ms
