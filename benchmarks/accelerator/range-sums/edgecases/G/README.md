# Recognizing loop keywords inside range sums

Four examples place the letters `for` at different positions in names. A suffix sits immediately before the loop keyword. A prefix appears in both an index and a signed parameter. Other names combine fragments of `in`, `sum` and `range`, or repeat `for` twice before a distinguishing digit. Splitting on a substring can break any of these names.

The remaining examples distinguish chained subtraction from explicit grouping, preserve a constant tree over an empty range, combine scattered terms up to the coefficient limit and multiply across five nested loops. Zero coefficients still occupy their columns.

Run `python3 -IBS -bb check.py`. The checker inspects Python syntax trees, collects bound terms and compares the handwritten results recursively, including exact types. It never iterates over the ranges.
