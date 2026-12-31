# Independent choices between joins

Each sum uses two internally joined groups and one independent table.
The loops can interleave. In `copies`, duplicates multiply a constant.
In `cross`, products span both groups. In `pairs`, two columns each sum
to zero but their paired products add to twelve. In `cancel`, only the
term containing the signed weight disappears.

In `orphan`, both children match different parents. In `vacant`, an empty
independent table eliminates every contribution. The `large` case tests
exact integers beyond 64 bits. The `expand` case distributes into 64
terms and counts matches from a row omitted from the arithmetic.
