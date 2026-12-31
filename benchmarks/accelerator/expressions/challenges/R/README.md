# Opposite bounds on one parent column

Two children may compare against the same parent value while selecting opposite sides of it. At zero, the strict example pairs one smaller row with one larger row. Admitting both copies of the tie on each side gives nine pairs. Their products sum to zero, so dropping that group loses nine matches.

Combine child results before grouping parent rows. In the crossed example, one row of label 4 satisfies the lower bound and another satisfies the upper bound. Neither satisfies both.

Run `python3 -IBS -bb check.py` to enumerate the eight examples. Reversing the order of rows preserves every answer. Reusing the first ordered comparison for every sibling on that column breaks all eight.
