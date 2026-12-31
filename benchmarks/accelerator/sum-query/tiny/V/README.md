# Scalar sums for small table products

Use this for one query with up to 128 rows per table and 4,096 combinations
before filtering. The solver processes edges in order. Each match selects
aligned row references throughout the parent’s component. This preserves
duplicates and correlations between fields. An empty match ends the call.
Independent choices remain separate, including edges that admit every pair.

Single rows and literals stay scalar. Other arithmetic uses lazy vectors of
integers. The final sum distributes over addition and subtraction. A product
of two independent vectors uses their separate sums. Unused components still
multiply the answer by their sizes.

Mixed expressions can require a full traversal of surviving combinations.
Dense filters may copy many references before a later filter discards them.
For very short queries, building iterators can outweigh the work saved.
