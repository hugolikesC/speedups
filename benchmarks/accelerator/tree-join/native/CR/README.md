# Shared key directories for weighted tree joins

Each slot counts matching row choices and sums their weight products. Alternative rows add both quantities. Once a join key is fixed, branches are independent. Counts multiply and distributivity gives the product of the sums. A zero sum can still represent many matches.

Every match needs the key in the smallest table linked by that equality. This table bounds a directory shared by all such branches. Narrow ranges use offsets. Sparse keys require hashing. Star branches reuse a scratch array. Children on other columns contribute factors before the parent rows are grouped.

Checking equal lengths, matching keys by position and strict ordering on every edge costs a pass. Success permits positional multiplication and direct output for ordered join labels.

The native method assumes counts and sums of absolute products never exceed 2^120. Twelve summary arrays of 65,536 pairs need 24 MiB altogether, excluding directories, inputs and results.
