# Sum out a table at its last shared product

The planner marks each expression with the tables it reads. For a multiplication, each side keeps fields needed by the other side or by a surrounding product. The remaining tables can be summed independently by distributivity. Addition repeats each operand for every choice in tables that only the other operand uses.

For example, eight independent factors with two summands each reduce to eight integer sums. Expanding the whole product would create 256 terms. A product of fields from one table goes directly to a row sum.

Where fields must remain symbolic, sorted tuples of column numbers identify like terms. Repetitions encode powers. Each distinct local product is summed over physical rows once per call. This preserves correlations, duplicates and signed cancellation. A missing factor contributes the table length.

Many overlapping products can keep most terms alive. Each distinct local product can then require a separate scan, with additional arithmetic for large integers.
