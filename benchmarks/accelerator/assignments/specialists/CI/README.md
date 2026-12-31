# Counting paired cuts by complete frames

One tick cuts two strips at the first jig setting. The second setting becomes the first, and the old first setting gains one pitch. After two ticks both settings have advanced by one pitch and are back in their original order.

Let f be the number of complete frames. Counting one strip from each pair, the first frame contributes the sum of the two starting lengths. Each successive frame adds twice the pitch to that contribution. The total is f times the starting sum plus f times (f minus one) times the pitch. An odd final tick uses the advanced first setting and rotates the jigs once more.

Doubling this total gives usable millimetres. Each tick also consumes two blade widths. Subtracting both quantities from stock preserves the combined ledger balance. The calculation accepts signed settings and negative balances without enforcing physical limits.

The shortcut uses a fixed number of integer operations and no history. Integer widths grow logarithmically with the horizon.
