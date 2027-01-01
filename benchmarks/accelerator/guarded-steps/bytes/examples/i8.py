"""How many bits does a predictive sample stream need with five-bit small residuals and nine-bit literal escapes?"""


def solve(data, seed):
    estimate = seed % 256
    escapes = 0
    bits = 0
    for x in data:
        delta = x - estimate
        if delta < -8 or delta > 7:
            bits += 9
            escapes += 1
            estimate = x
        else:
            bits += 5
            estimate += (delta + 2) // 4
    return bits, escapes, estimate


def control(data, seed):
    estimate = seed % 256
    escapes = 0
    for sample in data:
        if -8 <= sample - estimate < 8:
            estimate = (3 * estimate + sample + 2) // 4
        else:
            estimate = sample
            escapes += 1
    return len(data) * 5 + 4 * escapes, escapes, estimate
