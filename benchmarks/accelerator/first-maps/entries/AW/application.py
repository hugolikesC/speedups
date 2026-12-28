"""Count tile files for a museum's zoomable image archive."""


def label():
    return "Zoom tile counts for museum images"


def unique(seed, n):
    # Walk a 15-bit by 15-bit grid of offsets from a 1025-pixel side.
    start = seed * 75731
    items = []
    for i in range(n):
        offset = (start + i * 75401131) & 0x3FFFFFFF
        right = 1024 + (offset >> 15)
        bottom = 1024 + (offset & 32767)
        items.append((right << 16) | bottom)
    return tuple(items)


def convert(item):
    """Count every 256-pixel tile from full size through the first single tile."""
    width = (item >> 16) + 1
    height = (item & 65535) + 1
    total = 1  # The overview always needs one tile.
    while width > 256 or height > 256:
        total += ((width + 255) // 256) * ((height + 255) // 256)
        width = (width + 1) // 2
        height = (height + 1) // 2
    return total


def fast(items):
    # The high byte of each last pixel coordinate is its last tile index.
    grids = {}
    results = []
    for item in items:
        key = (item >> 8) & 0x00FF00FF
        total = grids.get(key)
        if total is None:
            x = key >> 16
            y = key & 255
            extent = x | y
            total = (x + 1) * (y + 1)
            if extent:
                total += ((x >> 1) + 1) * ((y >> 1) + 1)
            if extent >= 2:
                total += ((x >> 2) + 1) * ((y >> 2) + 1)
            if extent >= 4:
                # Jump three levels. The same table holds exact suffix totals.
                smaller = (key >> 3) & 0x00FF00FF
                tail = grids.get(smaller)
                if tail is None:
                    a, b = x >> 3, y >> 3
                    tail = 1
                    while a or b:
                        tail += (a + 1) * (b + 1)
                        a >>= 1
                        b >>= 1
                    grids[smaller] = tail
                total += tail
            grids[key] = total
        results.append(total)
    return tuple(results)
