# Summing independent tables inside an expression tree

Mark each subtree with the tables it references. Keep a table symbolic while another branch still needs its row. At the smallest subtree containing every use, replace each product of that table’s fields by its sum over physical rows. Multiply fields from the same row together before summing. This preserves correlations and counts duplicates. Cache each distinct local sum during that elimination.

A subtree returns an integer polynomial and the number of row choices already included. The two children have eliminated disjoint tables. Products therefore multiply directly. For addition or subtraction, repeat each child’s contribution once per choice already included by its sibling. At the root, multiply by the sizes of unused tables.

Seven bits per exponent suffice for at most 64 leaves. Independent factors can collapse before distribution. Widely shared tables can keep up to 256 terms alive, and many different local products may each require another full table scan.
