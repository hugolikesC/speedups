# Linear RGB readouts for vector paints

A drawing inspector lists each object's fill and stroke. A designer moving those colors into a linear-light renderer needs both the original sRGB channel numbers and the corresponding linear values. The inspector produces one printable byte string for each paint record, in the original order.

Each record ends in a hash sign and six hexadecimal digits in red, green, blue order. The colors are opaque, with eight bits per channel and no profile overrides. For example, `Board3 Object0007 fill #ff8000` prepares the integer `0xFF8000` and displays

```
#FF8000  R 255 -> 1.00000  G 128 -> 0.21586  B 0 -> 0.00000
```

For a channel number c, the conversion starts with u = c / 255. Up to and including 0.04045, the linear value is u / 12.92. Above that point it is ((u + 0.055) / 1.055) raised to the power 2.4. The display rounds each result to five decimal places.

## Distinct records and repeated colors

The synthetic board gives each object a fill record and a stroke record, with a final fill alone for odd record counts. The object number and paint role distinguish records even for a single-color board. The palette starts at a seed-dependent offset. Each successive palette entry adds an odd step modulo 2 to the power 24. An odd step visits every 24-bit value before repeating, so the first k entries are distinct. Record i selects entry i modulo k.

## Reuse within one request

The direct calculation parses the packed color, converts the three channels and formats a row. Caching by packed color can skip the conversion and formatting for repeated colors on different objects.

The handwritten batch implementation looks up the six digits before parsing. It builds a row once per spelling, always displaying uppercase hexadecimal. Mixed case can give the same color more than one entry. Within each new row, the channel text depends only on the channel number. A shared list of 256 slots holds these nonempty text fragments as needed. A green channel of 128 can therefore reuse the fragment first rendered for a red channel of 128, even if every complete color is different.

Both lookups start empty on each call. Besides the output, the implementation keeps the channel slots and one dictionary entry per distinct spelling. Small requests can pay for a list and dictionary with little reuse. With all colors distinct, the row dictionary takes space without avoiding any row assembly.

The checker compares the channel display against independent decimal arithmetic for every channel value and compares ordered results on hand examples, permutations, repeated records and mixed boards.
