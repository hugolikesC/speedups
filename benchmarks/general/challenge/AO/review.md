# Expanding byte records from known formats

The strongest fixed-width control is column translation. This competitor
keeps that useful primitive and changes how the columns are built. One
explicit-endian pack supplies the RGB or calibrated sample columns. Octal
digits follow repeating runs of 64, 8 and 1, so only three columns need
translation and the backslashes can be filled together. This removes
per-code formatting and width discovery when the format is known.

For unsigned byte counters, the original byte is always the first output
byte. Only high codes need an extra 1. An all-ASCII input is already the
answer. Otherwise probe four boundary values for an absent padding byte,
interleave a 1 or padding after each code and delete the padding. If all
four occur, append the marker pair (2, 0) for low codes and (1, 0) for
high codes. Replace the high pair with 1 first. Record endings are then
0 or 1, so deleting the low pair cannot consume a payload byte across a
boundary. This also works on the full alphabet.

The approach transfers to small structured alphabets. Arbitrary encoders
may still need to build every record. **Buffer traffic is the main risk.**
Translation and strided stores still touch every output column. With no
spare marker, the counter path fills a three-byte buffer per input and
performs two replacements. A simple indexed join could win there. All
paths take linear space and time for these bounded record sizes.

Run `python3 -B check.py /path/to/trial.py` against the reviewed source.
