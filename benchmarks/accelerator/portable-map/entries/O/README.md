# Gather repeated map results in input order

`run(function, items)` maps a pure deterministic function over a tuple.
Results must be immutable and interchangeable for equal keys of the same
supported type. A short tuple takes a direct map. For longer inputs,
reuse requires checking the type of every item against a single exact
built-in type, either `int`, `str` or `bytes`. Type identity avoids invoking
custom equality or hashing. Unsupported inputs always take the direct path.

The decision is local to each block of 512 positions. A unique prefix
therefore leaves later blocks free to exploit repetition. An exact match
to the preceding block replays its answer. Otherwise a few bounded
comparisons near the beginning, middle and end look for recurring keys.
These checks can favor direct mapping without hashing every new long
string. They can also miss scattered duplicates.

If the first key repeats after p positions, equal slices offset by p
prove that the entire block repeats its first p keys, with a possible
partial final cycle. Only that prefix needs mapping. When the check
fails, every position remains in consideration.

For a block with signs of reuse, a dictionary preserves first-occurrence
order. The function runs on missing keys in that order. Membership checks
allow results such as `False` and `None`. The built-in `operator.itemgetter`
gathers results from the table in position order, including duplicates.
Tuple repetition and slicing then restore any verified cycles. Hash
collisions never authorize reuse by themselves. Every direct map checks
its output length so a callback raising `StopIteration` causes a
`RuntimeError`. Other callback exceptions propagate.

The per-call table clears before it would exceed 3072 keys. Together with
the previous and current blocks this allows at most 4096 distinct retained
keys. Block scratch is bounded. The output and its assembly list take
linear space. The type pass, extra comparisons on long common prefixes,
table churn and inaccurate sampling can all outweigh the work saved,
particularly for cheap functions.

Run `python3 -B -bb check.py` with Python 3.10 or newer to check ordering,
changing repetition, type boundaries, collisions, eviction and exceptions.
