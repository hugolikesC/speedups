"""Estimate Rice code bits for a scanline using clipped linear prediction."""


def solve(data, seed):
    older = seed % 256
    last = older
    width = seed % 4
    scale = 1 if width == 0 else 2 if width == 1 else 4 if width == 2 else 8
    bits = 0
    for x in data:
        prediction = 2 * last - older
        if prediction < 0:
            prediction = 0
        elif prediction > 255:
            prediction = 255
        error = x - prediction
        folded = 2 * error if error >= 0 else -2 * error - 1
        bits += 1 + width + folded // scale
        older = last
        last = x
    return bits


def control(data, seed):
    prior = seed & 255
    delta = 0
    shift = seed & 3
    units = 0
    for value in data:
        estimate = prior + delta
        if estimate < 0:
            error = value
        elif estimate > 255:
            error = value - 255
        else:
            error = value - estimate
        units += ((error << 1) ^ (error >> 8)) >> shift
        delta, prior = value - prior, value
    return units + (1 + shift) * len(data)
