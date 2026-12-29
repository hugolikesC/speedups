# Tile manifests for rotated artwork scans

An image viewer stores each scan as a sequence of tiled zoom levels. Before reserving space it needs the oriented dimensions and the starting tile index of each level. Multiple scans can share dimensions and orientation even though their asset numbers differ.

## Record and reply

A record is printable ASCII bytes. It contains a 13-digit asset number, a vertical bar, a rotation code, a space and the stored width and height separated by a lowercase x. The dimensions are canonical decimal integers from 1 through 16384 without leading zeros. R0 through R3 specify clockwise quarter turns. The asset number identifies the scan in the caller's ordered list. Removing that number and separator gives the complete input for planning its tiles.

For example, the record `0000000000042|R1 1280x720` gives the prepared value `R1 1280x720` and the following reply.

```text
R1 720x1280 3x5@0 2x3@15 1x2@21 1x1@23
```

One quarter turn swaps the dimensions. At full size, 720 by 1280 pixels occupy three columns and five rows of 256-pixel square tiles, counting partial edge tiles. A level stores its tiles in row order. The next level therefore starts at index 15 and covers 360 by 640 pixels in six tiles. Each step halves both dimensions, rounding up, until one tile suffices. The reply keeps the rotation instruction, reports the oriented dimensions and lists each grid with its zero-based start.

## Reuse within one request

The direct calculation follows pixel dimensions through every zoom level. The batch implementation shares complete manifests by prepared value. For a new value it keeps the original decimal text, swapping the axes on odd turns, and looks up the level list by the ordered pair of initial tile counts.

The second lookup also works for different scan sizes. Halving a pixel extent with upward rounding and then counting tiles gives the same count as halving the current tile count with upward rounding. Both count groups of up to 512 original pixels. Applying this identity on each axis at every step determines all smaller grids. Their areas determine every starting index. Exact pixel dimensions and rotation stay in the individual header.

Each job starts with empty tables. There are at most 64 choices per grid axis and seven levels per manifest. The tables take space for distinct prepared values and distinct starting grids, in addition to the ordered answers. For a short batch or one with little sharing at either level, the lookups and allocations can cost more than the work they save.

## Synthetic records and checks

Each seed reserves a separate range of 8192 asset numbers. The generator cycles through k specifications. Within a cycle an odd stride modulo 8192 produces distinct stored heights. Width follows one of five aspect ratios, rounded to the nearest pixel. Height, aspect ratio and turn depend only on the seed and the position within the cycle.

The checks cover both visible seeds, reordered and mixed records, repeats, empty batches and hand-worked manifests. A separate calculation counts tile origins in the original image at doubling spans. It checks every starting grid with two different sets of pixel dimensions.
