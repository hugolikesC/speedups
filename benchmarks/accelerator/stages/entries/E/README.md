# Dual-unit length labels for decorative trim

A shop prints one shelf label per roll. Its ticket feed supplies a serial followed by a length in the supplier's units. The printer keeps the serial in a separate column and needs the corresponding length labels in the original order.

For example, `R00000000010001 2.54 cm` gives the intermediate string `2.54 cm` and prints as `25.4 mm / 0 ft 1 in`. Another roll can use the same label even when its serial differs.

## Input and rounding

A valid ticket begins with `R`, ten batch digits, four roll digits and a space. The length comprises one to six decimal digits, a point, two fractional digits, a space and a unit. The unit can be mm, cm, m, in, ft or yd, or the corresponding singular or plural English name. Metric names permit British and American spelling. Case and one final period are optional variations. The functions assume this input format and do no general validation.

`prepare` removes the fixed-width prefix. `finish` converts hundredths of the named unit to integer micrometres. It rounds independently to the nearest tenth of a millimetre and the nearest sixteenth of an inch, with ties rounded up. This matters for 0.79 mm and 0.80 mm, which both display as 0.8 mm but fall on opposite sides of half a sixteenth. Rounding before splitting off whole feet handles carry. The remaining inch fraction is reduced.

## One batch at a time

`fast` collects the labels in order. Each distinct length string needs one conversion. For a new string, a second dictionary reuses the exact unit spelling's conversion factor. A foot contains 192 sixteenths, so a list of 192 slots can hold every possible inch suffix. Filling slots on demand lets different lengths share the work of reducing and formatting fractions. All three tables expire on return.

For a batch of n tickets with k distinct length strings, the method performs n prefix slices and k conversions. It keeps k label entries, at most k unit entries and at most 192 suffixes, plus the output. It can lose on small batches or varied lengths where allocation, hashing and retained strings cost more than the saved formatting.

## Reproduction

Run `python3 -B -bb check.py` with Python 3.10 or newer. The checks include worked examples, independent rational arithmetic, reordered inputs and mixed batches.

`make(seed, n, k)` generates synthetic tickets. The serial distinguishes rolls. Dividing the position modulo k by six gives a row and a unit slot. Slots have disjoint spellings. Within a slot the row advances the quantity by 73 modulo 2048 before scaling. Since 73 is odd and each slot has at most 1366 rows, quantities cannot repeat within a slot before the cycle restarts at k. Neither conversion path needs this layout of repeats.
