"""What is the exact grayscale population variance numerator when the denominator is the square of the pixel count?"""


def solve(data, seed):
    count = 0
    total = 0
    squares = 0
    for x in data:
        count += 1
        total += x
        squares += x * x
    return count * squares - total * total


def control(data, seed):
    if len(data) <= 512:
        squares = sum(x * x for x in data)
    else:
        # The two byte tables cost 512 entries to construct.
        low = bytes(i * i % 256 for i in range(256))
        high = bytes(i * i // 256 for i in range(256))
        squares = sum(data.translate(low)) + 256 * sum(data.translate(high))
    total = sum(data)
    return len(data) * squares - total * total
