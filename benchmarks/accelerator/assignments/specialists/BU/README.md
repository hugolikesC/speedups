# Jumping to a booklet section

A folded sheet carries four pages. Each step advances the sheet number by the fixed section size s and advances the front left page by 4s. After t steps the sheet number has therefore moved by ts and the front left page has moved by 4ts.

The two front labels are assigned simultaneously. The new front right label is one greater than the previous front left label. For any positive t, subtract 4s from the final front left label and add one to recover that value. The back labels then use the new front pair. Zero steps preserve every original label.

Only the initial sheet number, section size and front left label affect a positive run. The formula also works with negative sizes, zero sizes and inconsistent page labels, even though these may describe no printable booklet.

The fixed rule requires a constant number of integer operations and temporary values. Arithmetic cost depends on integer width. Changing the section size between steps would require a different calculation.
