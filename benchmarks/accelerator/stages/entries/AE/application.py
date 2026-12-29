"""Print dimensional weight labels from scanned package volumes."""

_BAND = 500_000  # Cubic millimetres per tenth of a kilogram.


def label():
    return "Dimensional weight labels for shipping cartons"


def make(seed, n, k):
    """Vary the exact volume within each recurring shipping band."""
    group, start = divmod(seed, 9999)
    volumes = []
    for i in range(n):
        band = 1 + (137 * start + 73 * (i % k)) % 9999
        below_limit = (group + 17 * start + 173 * i) % _BAND
        volumes.append(band * _BAND - below_limit)
    return tuple(volumes)


def prepare(item):
    """Encode the rounded weight in the manifest's four-digit field."""
    return str((item + 499_999) // _BAND).zfill(4)


def finish(value):
    """Print the manifest field with one decimal place and a unit."""
    whole = value[:-1].lstrip("0") or "0"
    return f"{whole}.{value[-1]} kg"


def fast(items):
    rounding = _BAND - 1
    labels = {}
    output = []
    for volume in items:
        band = (volume + rounding) // _BAND
        text = labels.get(band)
        if text is None:
            text = f"{band // 10}.{band % 10} kg"
            labels[band] = text
        output.append(text)
    return tuple(output)
