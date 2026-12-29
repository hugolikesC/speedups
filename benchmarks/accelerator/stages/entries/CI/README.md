# Gallery image dimensions after rotation

A static gallery reserves space for each still image before the image loads.
Its renderer already applies the recorded rotation. The export supplies the
displayed width, height and a layout class as ASCII HTML attributes.

For example, the byte record `0000000001/0002|1920x1080@1` identifies image
2 in collection 1. Its text profile is `1920x1080@1`. One clockwise quarter
turn puts the long edge on the vertical axis, so the export emits
`width="1080" height="1920" class="portrait"` as bytes.

## Manifest format

The prefix consists of ten collection digits, a slash, four image digits
and a vertical bar. The remaining field contains two positive decimal
pixel counts separated by a lowercase x, followed by an at sign and one
digit from 0 through 3. Pixel counts have no leading zeros. Each digit
after the at sign counts quarter turns.

The synthetic catalog varies both axes in steps of eight pixels. A profile
code combines two axes with 512 possible values each and four rotations.
The generator advances by an odd step modulo a power of two, so distinct
residues in the requested pool receive distinct codes. Image numbers keep
the original records unique when a collection reuses a profile.

## Reusing layouts

The direct pipeline extracts the text profile, parses both numbers and
formats the display attributes. A collection exported in a few standard
sizes can share that last calculation across many different image numbers.

The batch implementation keeps the original ASCII digits and builds two
dictionaries for the call. An even turn preserves the axes and an odd turn
swaps them. The last bit of the ASCII digit distinguishes these cases.
Each dictionary uses the original size field as its key. Images rotated
by zero and two quarter turns can therefore share attributes, as can
images rotated by one and three.

For a new layout, the implementation compares digit counts first and
compares the digits themselves only at equal length. This gives the same
order as positive integer comparison and allows the digits to go straight
into the byte output. The rule depends on canonical decimal spelling.
A field such as `009` would need normalization.

Every record produces one output in arrival order. The dictionaries use
space proportional to the distinct size and turn-parity combinations in
the call. With many different dimensions, hashing and storing entries
may outweigh the saved conversions. Tiny batches also pay for setup.
