"""How many white dots and constant-color runs result from dithering a repeating calibration ramp?"""


def solve(seed, n):
    start = seed % 256
    residual = seed // 256 % 255
    previous = -1
    runs = 0
    white = 0
    for pixel in range(n):
        gray = (start + 17 * pixel) % 256
        residual += gray
        if residual >= 255:
            residual -= 255
            bit = 1
            white += 1
        else:
            bit = 0
        if bit != previous:
            runs += 1
        previous = bit
    return white, runs, residual


def control(seed, n):
    level = seed % 256
    carry = seed // 256 % 255
    if not n:
        return 0, 0, carry
    # The 256 distinct levels sum to 128 * 255, restoring the carry.
    repeats, tail = divmod(n, 256)
    runs = total = 0
    first = (carry + level) // 255
    previous = -1
    extra = partial = 0
    end = carry
    for i in range(256 if repeats else tail):
        total += level
        bit, carry = divmod(carry + level, 255)
        if bit != previous:
            runs += 1
        previous = bit
        level = (level + 17) % 256
        if i + 1 == tail:
            extra = total
            partial = runs
            end = carry
    joins = (repeats - 1 + bool(tail)) if repeats else 0
    merged = joins if first == previous else 0
    white = repeats * 128 + (seed // 256 % 255 + extra) // 255
    return white, repeats * runs + partial - merged, end
