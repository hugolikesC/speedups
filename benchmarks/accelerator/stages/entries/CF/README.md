# Storage for a photo viewer's zoom levels

A photo viewer reserves a buffer for each frame after rotating it for display. Each pixel takes four bytes. Each row starts on a 256-byte boundary and includes padding through the next boundary, with no further gaps between levels. Starting at full resolution, the viewer halves each side with integer division, keeping at least one pixel, until it includes the 1 by 1 image. The answer for each frame is the total number of bytes to reserve.

A manifest entry such as `00640x00480/1 frame-0000000000008` gives two five-digit dimensions, a quarter-turn count from zero through three, and a catalog ID. Both dimensions are between 1 and 65535. An odd turn swaps the axes. The intermediate integer stores the displayed width in the upper 16 bits and the height in the lower 16 bits.

The example displays at 480 by 640. The first three levels take 5120, 1280 and 320 units of 256 bytes. Starting at 60 by 80, each row fits in one unit. The last seven levels have 80, 40, 20, 10, 5, 2 and 1 rows. Together the levels need 6878 units, or 1,760,768 bytes. Without rotation, row padding changes the total to 1,673,472 bytes.

## Sharing work in one request

The direct calculation walks every level. The batch implementation puts the two digit fields in display order before parsing them. Their fixed widths make the concatenation an exact key for the same pair of dimensions. Different frames can therefore share a result even when their stored orientations differ.

On a miss, the loop stops once the width fits in 64 pixels. From that point the sum of heights down to one is twice the current height minus its population count. Each set bit worth a power of two contributes that power, half of it and so on down to one, totaling twice its value minus one. If the width takes longer to reach one, the difference in bit lengths adds the remaining single-row levels.

The table starts empty for each batch and stores one entry per distinct displayed size. With many unique sizes, forming keys and storing results can outweigh the shorter loop.

## Synthetic records

Sequential catalog IDs distinguish every record. An odd stride modulo 8192 visits every combination of 1024 widths and eight aspect ratios once before repeating. At the smallest width of 320, adjacent ideal heights already differ by at least 20 pixels, so rounding to even heights keeps the ratios distinct. Cycling through the first k combinations gives exactly k displayed sizes. The stored axes compensate for the rotation on each individual record.
