# Range totals at power-of-two boundaries

Overlapping blocks can give the right minimum and maximum while counting shared values twice in the sum. In `spike-65`, the window `[1, 64)` contains one nonzero value at index 32. Both 32-element blocks covering its ends contain that value. Adding their totals gives 4,294,967,294, twice the correct answer.

The smaller cases include every window over seven, eight and nine values. Each larger case varies both endpoints of 24 windows and pairs each original window with an empty one at its right edge. This checks whether an earlier aggregate leaks into an empty reply. In `floor-4096`, a total of −8,796,093,022,208 must be followed by `(None, None, 0)`. The descending case makes both extrema sensitive to endpoint errors.
