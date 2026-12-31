# How concentrated are incoming links within directories?

Compare each document in `traffic` with every document in `traffic2` from
the same direct directory. Sum the squared differences in incoming link
counts over ordered pairs. Links may originate anywhere. This measures
link structure in squared links. It says nothing about visits.

With the same snapshot on both sides, uniform counts contribute zero.
Counts of 1, 1 and 4 contribute 36 because four ordered pairs differ by
three. Larger directories carry more weight because they supply more pairs.

The specialist groups the shorter table by directory, storing count,
sum and sum of squares. These three totals give each peer’s contribution
by expanding the square. Identical table objects need only one scan.
Separate bindings can differ in size, order and content. Duplicate rows
retain their multiplicity.
