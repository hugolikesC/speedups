# Section labels for a workshop cut list

A cut list tracks individual pieces of rectangular hollow stock. Pieces cut from the same profile have different serial numbers but need the same display label. The catalogue identifies a profile with seven ASCII digits. The first three give the outside width in millimetres, the next three give the height, and the final digit gives the thickness of one wall in half-millimetre steps. The numeric piece identifier appends a five-digit serial number to that code.

The drawing assumes sharp corners, uniform walls and whole-millimetre outside dimensions greater than the combined thickness of two walls. Width and height keep their drawing orientation. The area is the nominal cross section occupied by material.

For example, piece 120080500017 belongs to section 1200805. Each wall is 2.5 mm thick. Subtracting the opening from the outer rectangle gives 120 times 80 minus 115 times 75, or 975 square millimetres. The display reads

    120 x 80 mm, wall 2.5 mm, opening 115 x 75 mm, area 975 mm2

## First request

The two-stage path drops the serial and restores leading zeroes for catalogue lookup. A renderer parses that code and formats the dimensions and area. Sharing the rendered result across identical codes avoids repeating the parsing, arithmetic and formatting.

The handwritten batch path uses the numeric prefix directly as its key. Fixed field widths make this equivalent to matching the seven digits. On a miss it splits the prefix with integer division and reuses the wall text across profiles. If opposing walls take up d millimetres, the area simplifies to `d * (width + height - d)`.

Both dictionaries start empty on each call. They retain one label per section and one wall string per thickness. When every section differs, the label dictionary stores each result for a single use. On short lists the dictionary setup can also outweigh the work saved.

## Synthetic pieces

The generator uses 64 widths, 64 heights and eight wall thicknesses. An odd stride visits every one of the 32,768 combinations before repeating because the pool size is a power of two. Cycling through the first k positions gives exactly k codes. The largest starting offset is 32,767. Adding up to 8,192 pieces keeps each serial within five digits, so the serial cannot change the section prefix.
