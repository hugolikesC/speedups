# Resolution badges for a media browser

A contact sheet shows the dimensions of each still as it will appear after rotation. A manifest row starts with two four-digit pixel counts separated by `x`, then `@`, the number of clockwise quarter turns from 0 through 3, a space and an asset name. Dimensions range from 1 to 9999. Pixels are square.

For example, `1920x1080@1 panel.jpg` and `1080x1920@0 frame.jpg` both display as `1,080 x 1,920 px, portrait, 9:16, 2.07 MP`. The one-turn image swaps its axes. The aspect ratio is reduced exactly. Megapixels are rounded to the nearest hundredth, with ties rounded up.

## Two ways to make the badge

The direct path packs the displayed width and height into one integer, reserving the last four digits for height. Both examples have size code 10801920. Division and remainder by 10000 recover the displayed dimensions even when the width had leading zeros. Different filenames and storage orientations can produce the same code, so one formatting result can serve multiple records.

The batch path uses the rotated digit strings directly. Each distinct side length is parsed and formatted once, whether it occurs as a width or a height. Each width has a dictionary of completed badges keyed by height. Different sizes can also share the same rounded megapixel text. Only that text is shared by area, since equal pixel counts can have different aspect ratios.

All dictionaries start empty on each call. Storage beyond the ordered output grows with the number of distinct side lengths, displayed sizes and rounded areas. Side lengths and areas can repeat even if every size is new. Short lists and images with little overlap can cost more in dictionary work than they save in formatting.

## Synthetic manifests

The generator walks a 256 by 256 grid of display sizes spaced eight pixels apart. The stride 7919 is odd and 65536 is a power of two, so the walk cannot repeat within its first 65536 steps. For a nonempty list, the position modulo k selects one of the first k steps. Each record has a separate asset number. The stored axes are swapped for odd turns so preparing the row always recovers its assigned display size.
