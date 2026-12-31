# Byte offsets for a printer log queue

A viewer keeps 16 lines of a printer log ready for display. Each record has a heading, a detail line and a divider. Their contents can change, but each line type has a fixed payload width in bytes. A carriage return and line feed add two bytes per line.

The queue starts at head and ends just before tail. The three widths start with the line at head and follow reading order. Each tick consumes one line and admits another. Since 16 leaves remainder one on division by three, the incoming line has the second width. Rotating the widths prepares the next tick.

After three ticks both offsets advance by one record and the widths return to their original order. After t ticks each width contributes at most ceil(t / 3) times to either offset. The constant is 2t. Through 10^15 ticks all coefficients and constants fit in 51 bits. The model assumes uninterrupted input with no line wrapping or changes in layout.
