"""Preview a colored studio light cue over a cool standby wash."""

_RED = 24
_GREEN = 48
_BLUE = 80


def label():
    return "Studio cue crossfades for an RGB565 preview"


def unique(seed, n):
    """Sample distinct packed mix and RGB settings from a 32-bit cycle."""
    start = seed * 0x75439D2B
    return tuple((start + i * 0x35274D91) & 0xFFFFFFFF for i in range(n))


def convert(item):
    """Blend in 8-bit console levels, round, then truncate to RGB565."""
    mix = item >> 24
    keep = 255 - mix
    red = (item >> 16) & 255
    green = (item >> 8) & 255
    blue = item & 255
    red = (red * mix + _RED * keep + 127) // 255
    green = (green * mix + _GREEN * keep + 127) // 255
    blue = (blue * mix + _BLUE * keep + 127) // 255
    return ((red >> 3) << 11) | ((green >> 2) << 5) | (blue >> 3)


def fast(items):
    """Blend all three channels in one integer, then gather the screen bits."""
    if len(items) < 8:
        return tuple(map(convert, items))

    sample = items[:64]
    group = 8 * len(set(sample)) <= 7 * len(sample)
    work = dict.fromkeys(items) if group else items

    # Copy the color three times and retain bytes at bit offsets 0, 32, 64.
    copies = (1 << 48) | (1 << 24) | 1
    units = (1 << 64) | (1 << 32) | 1
    channels = 255 * units
    wash = (_RED << 64) | (_GREEN << 32) | _BLUE

    # For each blended numerator t, (t + 128) * 257 has the rounded
    # level in bits 16..23. Fold the fixed part into one batch constant.
    fixed = wash * 65535 + units * 0x8080
    keep = (0xF8 << 80) | (0xFC << 48) | (0xF8 << 16)
    gather = (1 << 53) | (1 << 27) | 1

    pixels = []
    append = pixels.append
    for item in work:
        rgb = ((item & 0xFFFFFF) * copies) & channels
        blended = fixed + (rgb - wash) * ((item >> 24) * 257)
        append((((blended & keep) * gather) >> 72) & 0xFFFF)

    if group:
        if len(pixels) == 1:
            return (pixels[0],) * len(items)
        palette = dict(zip(work, pixels))
        return tuple(map(palette.__getitem__, items))
    return tuple(pixels)
