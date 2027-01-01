"""Count white dots and propagated error energy in a one-dimensional dither pass."""


def solve(data, seed):
    carry = seed % 255 - 127
    whites = 0
    energy = 0
    for x in data:
        value = x + carry
        if value >= 128:
            whites += 1
            value -= 255
        carry = (7 * value + 8) // 16
        energy += carry * carry
    return whites, energy, carry


def control(data, seed):
    # The quantization error is always between -127 and 127.
    diffuse = tuple((7 * err + 8) >> 4 for err in range(-127, 128))
    tail = seed % 255 - 127
    total = lit = 0
    for pixel in data:
        sample = pixel + tail
        if sample < 128:
            tail = diffuse[sample + 127]
        else:
            lit += 1
            tail = diffuse[sample - 128]
        total += tail * tail
    return lit, total, tail
