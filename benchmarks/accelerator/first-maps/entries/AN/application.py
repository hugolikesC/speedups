"""Group park amenities by map tile while retaining the amenity type."""


def label():
    return "Park amenity map tile keys"


def unique(seed, n):
    """Place four fixtures eight metres apart in each synthetic plot."""
    layout = seed - 1
    first_park = layout >> 20
    items = []
    for i in range(n):
        group, fixture = divmod(i, 4)
        park_offset, plot = divmod(group, 64)
        row, column = divmod(plot, 8)
        park = first_park + park_offset
        kind = (layout + group) & 15
        # Vary each row of fixtures within its own 512 metre plot.
        x_offset = ((layout >> 4) + 37 * group + 17 * kind) & 255
        y_offset = ((layout >> 12) + 79 * group + 31 * kind) & 255
        east = column * 512 + 128 + x_offset + 8 * fixture
        north = row * 512 + 128 + y_offset
        items.append((park << 28) | (north << 16) | (east << 4) | kind)
    return tuple(items)


def convert(item):
    """Repack the same park and type at the tile's southwest corner."""
    park = item >> 28
    north = (item >> 16) & 4095
    east = (item >> 4) & 4095
    kind = item & 15
    tile_row = north // 64
    tile_column = east // 64
    return (park << 28) | (tile_row << 22) | (tile_column << 10) | kind


def fast(items):
    # Rounding each coordinate down clears its six low bits in place.
    keep = ((1 << 40) - 1) ^ ((63 << 16) | (63 << 4))
    return tuple(map(keep.__and__, items))
