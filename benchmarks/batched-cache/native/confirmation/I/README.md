# Two pixel preview workloads

In `cases.py`, `cases(seed)` yields two triples of `(name, evaluate, batches)`. Each batch is a scanline, read left to right. Rows run from top to bottom. Each request is a lowercase hexadecimal string and each answer is three bytes in red, green, blue order.

Run the checks here with Python 3.10 or newer and the standard library.

```sh
python3 -B check.py
```

## Indexed cloth swatches

`i-twill` scans three 24 by 24 swatches in succession. Each uses a repeating pattern of five colored bands and their mirror image along both axes. The visible thread switches between the two axes every two crossings, offset by one crossing on each row. This produces diagonal ribs with many recurring colors.

Each two-character code selects one entry from a fixed palette. Its 216 colors use six levels per channel from 0 through 255 in steps of 51, with blue changing fastest. The callback is a single table lookup.

## Layered paint preview

`i-dabs` draws eight soft brush marks on a 40 by 30 horizontal gradient. Their centers vary around a four by two grid. Inside each mark, opacity falls with squared distance from the center. A pixel only includes marks that cover it.

A key starts with an opaque RGB base followed by one RGBA sample per covering mark, from bottom to top. Each channel occupies two hex digits. A sample stores its original color and a separate opacity. The callback decodes the key and blends each sample over the current color. With alpha `a`, the new channel is `(a * ink + (255 - a) * old + 127) // 255`. Rounding happens after each layer in byte space. There is no color space conversion. The gradient distinguishes columns. Sample stacks can repeat across rows, especially away from overlaps.

## Setup and scope

The palette is fixed at import. Before evaluation, SHA-256 of the seed and design or mark number supplies deterministic drawing parameters. Setup constructs the rows, computes coverage and encodes each pixel separately. These steps are outside the callbacks. The streams model already prepared pixel requests and omit file decoding, display and full image processing. An image engine may process whole arrays at once.

| Stream | Seed | Rows | Pixels | Distinct keys |
|---|---:|---:|---:|---:|
| i-twill | 325741 | 72 | 1728 | 15 |
| i-twill | 918353 | 72 | 1728 | 13 |
| i-dabs | 325741 | 30 | 1200 | 1134 |
| i-dabs | 918353 | 30 | 1200 | 820 |

`check.py` verifies the ordered inputs and replay for both seeds. It checks every answer by decomposing palette indices into base-six digits or using exact fractions for the channel changes.
