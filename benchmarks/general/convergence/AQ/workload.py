"""Recover the fractional energy register from desktop power samples."""

from random import Random


_LABEL = "Desktop power meter carry across sample batches"
_UNITS_PER_TICK = 180
# Minimum and maximum nominal watts, followed by sample jitter in watts.
_LOADS = ((1, 4, 1), (20, 38, 3), (48, 96, 10), (125, 230, 20))


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    # One watt for two seconds adds one unit to the fractional register.
    table = tuple(bytes((carry + watts) % _UNITS_PER_TICK
                        for carry in range(_UNITS_PER_TICK))
                  for watts in range(256))
    histories = []
    for _ in range(24):
        initial = draw(_UNITS_PER_TICK)
        remaining = 30 * (60 + draw(61))
        samples = bytearray()
        while remaining:
            # Standby, idle, interactive use or sustained work.
            mode = (0, 1, 1, 2, 2, 2, 3, 3)[draw(8)]
            low, high, jitter = _LOADS[mode]
            nominal = low + draw(high - low + 1)
            count = min(remaining, 30 + draw(271))
            for _ in range(count):
                samples.append(nominal + draw(2 * jitter + 1) - jitter)
            remaining -= count
        histories.append((initial, bytes(samples)))
    return {_LABEL: (table, tuple(histories))}


def special(label, table, histories):
    """Each raw watt reading is an additive increment modulo the register size."""
    modulus = len(table[0])
    return tuple(sum(samples, initial) % modulus for initial, samples in histories)
