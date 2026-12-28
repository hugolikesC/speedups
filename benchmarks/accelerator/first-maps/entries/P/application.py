"""Count the tiles needed to publish high-resolution exhibition images."""


def label():
    return "Museum image pyramid tile counts"


def unique(seed, n):
    # Width minus one occupies the high field, height minus one the low 20 bits.
    # The odd width step visits all 32768 offsets before it repeats.
    x = seed * 1733
    y = seed * 2593 + (seed >> 15)
    records = []
    for i in range(n):
        width = 512 + ((x + i * 509) % 32768)
        height = 512 + ((y + i * (i + 353)) % 32768)
        records.append(((width - 1) << 20) | (height - 1))
    return tuple(records)


def convert(item):
    """Count every 256-pixel tile, including partial edges, down to one pixel."""
    width = (item >> 20) + 1
    height = (item & 0xFFFFF) + 1
    total = 0
    while True:
        total += ((width + 255) // 256) * ((height + 255) // 256)
        if width == height == 1:
            return total
        width = (width + 1) // 2
        height = (height + 1) // 2


def fast(items):
    """Share tile grids and their smaller levels within this batch only."""
    grid_mask = (0xFFF << 20) | 0xFFF
    # Once a larger grid becomes 1 by 1 there are nine single-tile levels.
    totals = {0: 9}
    result = []
    for item in items:
        # Drop eight bits per dimension. Keep the two remaining fields apart.
        grid = (item >> 8) & grid_mask
        if not grid:
            # A small original may start partway through the single-tile levels.
            result.append(1 + ((item >> 20) | (item & 0xFFFFF)).bit_length())
            continue

        count = totals.get(grid)
        if count is None:
            x = grid >> 20
            y = grid & 0xFFF
            count = (x + 1) * (y + 1)
            if x > 1 or y > 1:
                count += ((x >> 1) + 1) * ((y >> 1) + 1)

            # Two reductions allow even different original grids to share a tail.
            parent = (grid >> 2) & grid_mask
            tail = totals.get(parent)
            if tail is None:
                x >>= 2
                y >>= 2
                tail = 9
                while x or y:
                    tail += (x + 1) * (y + 1)
                    x >>= 1
                    y >>= 1
                totals[parent] = tail
            count += tail
            totals[grid] = count
        result.append(count)
    return tuple(result)
