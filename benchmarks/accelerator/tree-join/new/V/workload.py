"""Terrain legend references during a horizontal map pan."""

from random import Random


def _layers(rng, elevation):
    # The tens digit identifies the relief, water or transport legend.
    level = max(0, min(3, elevation + rng.choice((-1, 0, 0, 0, 0, 1))))
    yield 11, level
    if level >= 2:
        yield 12, level  # contours
    if rng.randrange(10) < 4 - level:
        yield 21, 0  # streams
    if rng.randrange(16) < 3 - level:
        yield 22, 1  # lakes
    if rng.randrange(6) < 4 - level:
        yield 31, rng.randrange(3)  # road class
    if rng.randrange(6) <= level:
        yield 32, 3  # trails


def generate(seed, n):
    """Read n visible tile-layer records in raster order across two views."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")
    rng = Random(seed)
    width = rng.randint(8, 16)
    shift = rng.randint(1, 3)
    direction = rng.choice((-1, 1))
    west = rng.randrange(-2048, 2048)
    north = rng.randrange(-2048, 2048)

    regions = {}
    tiles = []
    coverage = []
    layers = set()
    symbols = set()
    while len(coverage) < n:
        tile = len(tiles)
        row, col = divmod(tile, width + shift)
        x, y = west + col, north + row
        delta = -direction if col < shift else direction if col >= width else 0
        tiles.append((delta, x, y, tile))

        # Neighboring tiles share a coarse elevation with local variation.
        region = (x // 4, y // 4)
        if region not in regions:
            regions[region] = rng.choice((0, 1, 1, 2, 2, 3))
        for layer, symbol in _layers(rng, regions[region]):
            coverage.append((1, tile, layer, symbol))
            layers.add(layer)
            symbols.add((layer // 10, symbol))
            if len(coverage) == n:
                break

    # Only observed styles and symbols are installed in this legend.
    swatches = tuple((1, section, symbol, 100 * section + symbol)
                     for section, symbol in sorted(symbols))
    styles = tuple((1, layer, order, layer // 10)
                   for order, layer in enumerate(sorted(layers)))
    tables = swatches, styles, tuple(coverage), tuple(tiles)
    edges = ((0, 1, 3), (1, 1, 2), (2, 1, 3))
    return tables, edges, 3
