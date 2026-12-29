# Opaque previews for transparent palette swatches

A drawing app needs an opaque RGB preview for every slot in a palette displayed on white. Multiple slots can use the same color. The export keeps a result for each slot in the requested order.

Each record is a six-byte sort key stored as a big-endian integer. Its first four bytes are uppercase ASCII hexadecimal digits for red, green, blue and opacity, in that order. Its last two bytes identify the slot. The first stage extracts the four digits. The second stage parses them and prints an opaque color as seven ASCII bytes, including the leading number sign.

The preview blends in the stored RGB channel units. A digit with value c represents an eight-bit channel of 17 times c. An opacity digit a gives the foreground a weight of a out of 15, and the white background gets the remaining weight. The result is rounded to the nearest integer. For example, F008 means full red with opacity 8 out of 15. Red stays at 255, while green and blue each receive 7 fifteenths of 255, or 119. The preview is `#FF7777`.

## Reusing work inside one request

Dropping the slot bits leaves an integer that uniquely identifies the four stored bytes. The batch version looks up this integer before extracting or parsing any text. A hit supplies the entire formatted preview.

Even different colors can have the same opacity. The first distinct color at each opacity uses the ordinary conversion. A second distinct color triggers a table of the 16 possible channel results at that opacity. Each entry holds the two printed hexadecimal digits, indexed by the original ASCII byte. Red, green and blue all use the same table.

The table computes how far each channel lies below white, rounds that distance and subtracts it from 255. This gives the same rounding as the direct blend because 255 is an integer and fractions with denominator 15 cannot land halfway between integers.

All tables start empty for each request. The batch version stores one preview per distinct color and builds at most 16 channel tables. Two colors sharing an opacity can trigger a table that sees little use. Mostly distinct palettes also pay for a preview dictionary with few hits.

## Synthetic records

The generator cycles through k colors. An odd step modulo 65,536 visits every four-digit color before repeating, so the first k choices are distinct. The seed selects the starting color and the first slot. Even the highest starting slot plus 8,191 fits in 16 bits. The slot numbers distinguish the records independently of their colors.
