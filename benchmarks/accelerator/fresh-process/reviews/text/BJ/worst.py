"""Inspect saturated runs in three calibration patches on a grayscale scanline."""


def example(n):
    if type(n) is not int or not 1 <= n <= 4096:
        raise ValueError("Expected n between 1 and 4096")

    white = b"\xff"
    patches = (
        b"\x70" * 120 + white * 128,
        white * 8 + b"\x90" * 240,
        (white * 4 + b"\x50" * 4) * 31,
    )
    gap = b"\x31\x78\xff" * n
    data = gap.join(patches)

    # Slide a 128-pixel inspection window by eight pixels within each patch.
    stride = len(patches[0]) + len(gap)
    requests = tuple(
        (start, start + 128, white * length)
        for patch in range(len(patches))
        for start in range(patch * stride, patch * stride + 128, 8)
        for length in range(1, 17)
    )
    return data, requests
