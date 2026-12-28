"""Final smoothed brightness after a display's ambient light samples."""

from random import Random


def cases(seed):
    draw = Random(seed).random

    def below(n):
        return int(draw() * n)

    table = tuple(bytes((state + target) // 2 for state in range(256))
                  for target in range(256))
    histories = []
    for _ in range(16):
        duration = 3600 + below(3601)
        initial = level = below(256)
        samples = bytearray()
        while len(samples) < duration:
            target = below(256)
            ramp = 1 + below(20)
            for tick in range(1, ramp + 1):
                samples.append(level + (target - level) * tick // ramp)
            level = target

            # Steady light may still fluctuate across quantization boundaries.
            dwell = 45 + below(256)
            noise = below(4)
            if noise == 0:
                samples.extend(bytes((level,)) * dwell)
            else:
                for _ in range(dwell):
                    sample = level + below(noise + 1) - below(noise + 1)
                    samples.append(min(255, max(0, sample)))
        histories.append((initial, bytes(samples[:duration])))
    return {"Automatic display brightness smoothing": (table, tuple(histories))}


def _finish(table, initial, samples):
    end = len(samples) - 8
    if end < 0:
        state = initial
        for event in samples:
            state = table[event][state]
        return state

    # The last eight updates map incoming state s to (s + weight) // 256.
    a, b, c, d, e, f, g, h = samples[end:]
    weight = a + 2*b + 4*c + 8*d + 16*e + 32*f + 64*g + 128*h
    low, remainder = divmod(weight, 256)
    cutoff = 256 - remainder

    # An earlier sample equal to the cutoff leaves that cutoff unchanged.
    if end >= 64 and samples[end-1] == cutoff:
        block = bytes((cutoff,)) * 64
        while end >= 64 and samples.endswith(block, 0, end):
            end -= 64

    # floor((s + x) / 2) >= cutoff iff s >= 2*cutoff - x.
    while end and 0 < cutoff < 256:
        end -= 1
        cutoff = 2*cutoff - samples[end]
    return low + (initial >= cutoff)


def special(label, table, histories):
    return tuple(_finish(table, initial, events) for initial, events in histories)
