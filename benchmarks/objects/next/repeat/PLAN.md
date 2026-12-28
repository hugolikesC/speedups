# Does the selected UTF-8 writer help in fresh processes?

Use the [fixed choice](../CHOICE.md), the released A source and direct orjson 3.13.0. Compare three methods on exactly the ten application streams and four document exports from the [resumed comparison](../RESUMPTION.md). Report each group separately. Verify every reply against its compact UTF-8 bytes, and require exact dictionary order, types and values on reconstruction. No method selection here.

Run 18 fresh CPython 3.13 processes sequentially on the same host. Use a distinct hash seed in each. Load one binary per checked writer before timing. Each worker receives one array of compact UTF-8 reference objects per stream in memory. Rotate the groups, stream order and clock order. For a given clock and stream, start with one unscored pass of each method. Then score the three methods in one order and again in the reverse order. Cycle the six permutations across workers so every method appears equally often in each position.

- Fresh decodes the array with the standard JSON decoder before each timed pass. The decoded objects have never been encoded by the method being measured.
- Warm starts the same way, then encodes and checks the objects once before starting the timer with a new writer on those objects.
- Pipeline starts the clock before decoding with orjson.loads, a shared decoder. Include disposal of the decoded dictionaries.

Include binding, every encode, disposal of the writer and retention of all replies until the clock stops. Exclude file reads, startup, compilation and verification. For each group, clock and worker, sum the means of the two scored times for each stream. The primary follow-up is the median of the 18 ratios of orjson time to selected time on Fresh for the ten new streams. Report the range and strict wins, with both baselines on all three clocks. The repeated processes test variability on the same data and machine.
