"""Count pixels in a catalogue of origin-aligned image crops.

There is one crop for each integer point (x, y) strictly inside the
rectangle from (0, 0) to (width, height). Its area is x times y pixels.
A caller can specify just one limit, leaving a large default on the other.
"""


def crop_pixels(width=1_000_000_000, height=65_537):
    pixels = 0
    for x in range(1, width):
        for y in range(1, height):
            pixels += x * y
    return pixels


def scan_pixels(min_width, min_height):
    # A line scanner has fixed image limits. The operator supplies the
    # smallest crops to keep. A minimum of one admits every interior point.
    pixels = 0
    for x in range(min_width, 4096):
        for y in range(min_height, 1_000_000):
            pixels += x * y
    return pixels


def witnesses():
    # The choices of width and height are independent. Pairing the first
    # and last terms gives a mean of w/2 over the w-1 possible widths.
    # Multiply the two triangular sums, with both divisions exact.
    def area(w, h):
        return (w * (w - 1) // 2) * (h * (h - 1) // 2)

    return [
        (crop_pixels, (), {}, area(1_000_000_000, 65_537)),
        (crop_pixels, (8_388_609,), {}, area(8_388_609, 65_537)),
        (crop_pixels, (), {"height": 2051}, area(1_000_000_000, 2051)),
        (crop_pixels, (4097, 1_048_577), {}, area(4097, 1_048_577)),
        (crop_pixels, (32_769,), {"height": 134_217_729}, area(32_769, 134_217_729)),
        (crop_pixels, (), {"height": 999_999_937, "width": 16_384},
         area(16_384, 999_999_937)),
        (crop_pixels, (100_003, 1009), {}, area(100_003, 1009)),
        (scan_pixels, (1, 1), {}, area(4096, 1_000_000)),
    ]
