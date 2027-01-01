"""Sum grayscale output and bright pixels after compositing a uniform ink through a mask."""


def solve(data, seed):
    ink = seed % 256
    paper = seed // 256 % 256
    brightness = 0
    bright = 0
    for x in data:
        shade = (ink * x + paper * (255 - x) + 127) // 255
        brightness += shade
        if shade >= 192:
            bright += 1
    return brightness, bright


def control(data, seed):
    base = (seed >> 8) & 255
    span = (seed & 255) - base
    if len(data) < 256:
        total = highlights = 0
        for alpha in data:
            level = base + (span * alpha + 127) // 255
            total += level
            highlights += level >= 192
        return total, highlights
    ramp = bytes(base + (alpha * span + 127) // 255 for alpha in range(256))
    image = data.translate(ramp)
    return sum(image), len(image.translate(None, bytes(range(192))))
