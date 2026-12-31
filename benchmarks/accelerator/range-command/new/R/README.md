# Packed rectangular image crops

A crop exporter places a marker at the bottom center of a square image with side 2n − 1 pixels. It packs every bottom-aligned landscape or square crop containing that marker. Each side can extend zero through n − 1 pixels from the marker. For width w, heights run from one through w. Zero n denotes an empty export.

Each record stores a header, an optional quality tag per scanline and uncompressed pixels. All sizes are bytes. Overlapping crops store their pixels independently, without alignment padding.

Each horizontal placement contributes w headers and w(w + 1)/2 scanlines of w pixels. Across the n² placements, width is symmetric around n with variance (n² − 1)/6. This gives the first three power sums used by the specialist. It performs a fixed number of integer operations and allocates no images.

Run `python3 -IBS -bb check.py` for literal comparisons and independent binomial counts through n = 10¹².
