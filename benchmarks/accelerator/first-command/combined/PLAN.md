# First launch for a mix of six calculations

The [field decoder study](split/RESULTS.md) measures just the three fields of a prepared request. A launch includes more work. Compare the complete command with controls which also combine requests. Never multiply the reader ratio by a process ratio.

## Rule before timing

Use 24 synthetic [applications](applications.py), indexed from zero in the usual order. Use seed 591049 plus the index. Prepare all command input in compact JSON before timing. All requests are ready together. No result is held over from a previous process.

- **One** uses one of the four original requests, chosen cyclically to give six jobs of each type. Compare the original Packet 1.0.0 with both six-operation programs and Python.
- **Six** uses one of each kind and short inputs.
- **Small** uses 32 requests including short conditional and rounded formulas.
- **Large** uses 32 requests including long conditional and rounded formulas.
- **Full** uses 128 requests including long formulas.

Use the following controls on each mixed packet. Each gives exactly the same answers in the original order after the harness has combined the outputs. The comparison gives the split methods their ready-made subfiles and excludes reassembly time, favoring them.

1. **Standard** uses all six calculations with the ordinary field reader at [the earlier revision](https://github.com/hugolikesC/speedups/commit/6083eeba82c184b26356aedfe52aaa907360adf6).
2. **Together** uses the same six calculations with the selected field reader, including its fallback on other input spellings.
3. **Python** uses the installed portable Speedups 0.29.0 package in one fresh interpreter, with the same full file.
4. **Two** starts Packet 1.0.0 on the original four kinds and Together on just the two additional kinds, one after the other.
5. **Concurrent** starts the same two programs without waiting for the first one to exit. This control can use extra processors. Both outputs must arrive before the clock stops.
6. **Three** starts Packet 1.0.0, Curve 1.1.0 in batch mode and Together for the rounded jobs only, in sequence.

Use three shuffled blocks with ambient operating system caches. Pass two reverses the orders of jobs and methods. Use CPython 3.13 and 3.15 for the respective Python controls. Record launch through exit including the file read, calculation, output and capture. Installation, file preparation, input arrival, output verification and executable download are outside the timer. Require every printed byte and exit status to match. Divide the sum of baseline medians by the sum of Together medians. Disclose losses, especially for single requests and concurrent launches.

The release target is at least a 1.50× overall ratio against Two on each group of 32 and at least 1.20× on the full group in both passes. Require no more than a 10% increase against Standard overall in either pass. Only claim an improvement against Concurrent if the ratio exceeds 1.05× in both passes on the stated group. The reader alone needs at least 1.05× in both passes against Standard on Full to count as a measurable command improvement.
