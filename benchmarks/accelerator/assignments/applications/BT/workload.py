"""Storage for nested image proofs with padded margins."""

NAMES = ("width", "height", "pixels", "retained_bytes")
SOURCE = (
    "width, height, pixels = width + 16, height + 24, pixels + 24 * width + 16 * height + 384\n"
    "retained_bytes += 4 * pixels"
)


def generate(seed):
    width = 160 + 8 * ((17 * seed) % 61)
    height = 120 + 8 * ((11 * seed) % 31)
    pixels = width * height
    return width, height, pixels, 4 * pixels


def direct(state, ticks):
    width, height, pixels, retained_bytes = state
    for _ in range(ticks):
        width, height, pixels = width + 16, height + 24, pixels + 24 * width + 16 * height + 384
        retained_bytes += 4 * pixels
    return width, height, pixels, retained_bytes
