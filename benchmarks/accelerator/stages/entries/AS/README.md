# Palette labels for translucent vector fills

A vector editor exports a list of paths for a designer reviewing a 16-color illustration. Each path needs the displayed RGB value of its fill and the name of the nearest palette swatch. Paths can share a style even though each has its own address in the illustration.

For example, `path-0002 #FF000080 #FFFFFF` yields `#FF7F7F Muted red`. The fill is red with opacity 128 out of 255. The opaque white canvas contributes 127 to each of the green and blue channels. The hex value records the composite before palette matching.

## Rendering rules

The last 17 ASCII bytes always hold a fill in red, green, blue, alpha order and a canvas in red, green, blue order, each prefixed by a hash and separated by a single space. The fill uses straight alpha. The editor blends the encoded channels directly and rounds each result to the nearest integer. It measures squared Euclidean distance in this same RGB space. These rules describe a specific preview, with no color profile or perceptual correction.

The full palette row contains all eight combinations of 0 and 255. The muted row uses 64 and 191. Both rows switch from the low to the high level at 128 on each axis. The direct calculation selects the closest corner in each row and compares the two squared distances. The full row wins a tie.

## Sharing work

The generator gives every path a distinct sequence number. Its fill and canvas depend only on the seed and the path's zero-based position modulo the requested number of styles. An odd step through the 24-bit foreground colors visits all 16,777,216 possibilities before repeating, so each supported style index gets a different color.

The batch implementation stores the label for each complete fill and canvas pair on first use. Both fields matter. For example, `#80808080` produces Charcoal on black and Silver on white. The table belongs to one call and grows with the number of different pairs. Output stays in path order.

Even a new pair admits a shortcut. For each composite channel, let d be its distance from the nearer endpoint, 0 or 255. Moving that endpoint inward by 64 changes squared distance by `(d - 64)**2 - d**2`, which simplifies to `4096 - 128*d`. Summing over three channels gives a simple test. The full row wins when the three distances add to at most 96. That threshold depends on the two symmetric rows and the tie rule.

Repeated styles can avoid decoding, blending and formatting. For short lists or mostly different styles the dictionary can cost more than the arithmetic it saves.
