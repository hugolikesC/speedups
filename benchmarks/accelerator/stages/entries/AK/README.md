# Terminal palette indices for packed RGB pixels

A terminal preview receives pixel updates from a tiled image. Each integer
contains a pixel address above the low 24 bits, which hold red, green and
blue from most to least significant byte. The preview needs one palette
index per update in input order. Addresses stay with the caller. Equal
colors at different addresses can share a conversion because the preview
uses no dithering or blending.

The synthetic stream uses consecutive offsets within an 8192-pixel tile.
The high bits of the seed choose the tile and the low bits select the
first color. An odd stride modulo 2 to the power of 24 visits distinct
colors until the palette wraps. The stream cycles through the requested
number of those colors. Even the largest tile address and color together
fit below ten trillion.

## Choosing a color

The target reserves indices 0 through 15 for a user theme. Indices 16
through 231 form a color cube with channel levels 0, 95, 135, 175, 215
and 255, with blue changing fastest. Indices 232 through 255 are grays
from 8 through 238 in steps of ten. Squared distance uses the encoded RGB
bytes with equal weights. Ties favor the smaller index.

For example, RGB (95, 135, 175) has cube coordinates (1, 2, 3). Its index
is 16 + 36 + 12 + 3 = 67. RGB (4, 4, 4) ties black and the first gray,
so it maps to 16.

The direct conversion rounds each channel independently to find the
closest cube entry. It rounds the channel mean to find the closest gray
and compares the two distances.

## Sharing the work

The batch implementation masks off addresses and memoizes by color within
one call. It converts the first 64 distinct colors directly. On the next
miss it builds three rows indexed by channel and one by the channel sum.

For a level t fitted to p channels with sum s, removing the common sum of
squares leaves p times t squared minus 2 times t times s. A cube row uses
one channel and the gray row uses all three. The remaining cost varies
linearly with s between adjacent level midpoints. Integer ranges fill each
run. Multiplying costs by 256 leaves room to add the palette index. The
smaller packed integer wins on distance and then index. Its low byte gives
the result.

The rows occupy 1534 integer slots. The memo grows with distinct colors
and is discarded after the batch. Small jobs pay for the memo, and jobs
just above the setup threshold may barely use the rows. All-distinct
images can share row entries but get no hits in the color memo.
