# Pricing a row of illustrated tiles

A studio quotes the finishing cost of one horizontal row of a tiled mural. The row spans n tiles. The seed selects its vertical position and the prices in cents. Each integer column represents the centre of one tile.

A circular medallion has a plain fill and a detailed rim. Both circular boundaries belong to the rim. Tiles beyond the outer edge receive the background rate. A smaller, offset circle adds a foil charge over any underlying colour, including on its boundary. A row may miss the foil entirely or just touch it at one tile.

Each circle test compares squared distance with squared radius. Expanding the horizontal term gives a quadratic in the column. The direct loop instead subtracts the fixed vertical distance squared from each radius squared before scanning.

The quote assumes uniform prices per finish and ignores partial coverage, material waste and setup costs.
