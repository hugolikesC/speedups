# Which parent supports this row?

A semijoin removes rows that have no matching key across an edge. The fork and chain use identical tables. Moving one edge changes which leaf survives. Guessing the parent from table order loses a valid answer even if the final join uses the correct edges.

Other cases interleave branches, shift row positions during filtering and send a restriction through twelve tables. Two children can each match the same incoming key yet require different parent rows. Duplicate rows and cancelling weights still count. The last case keeps opposite ends of a 32-row table. An exhaustive check verifies all eight answers in both row orders.
