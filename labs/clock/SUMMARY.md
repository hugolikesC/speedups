# Advancing a simulation without replaying every step

A simulation can spend most of its time updating a few integer counters. Imagine that each tick adds one item to a queue, adds the old queue length to a running total, then charges a fee based on the previous total and length. How much will the simulation have charged after a trillion ticks? If the counters wrap at a chosen bit width, this lab can compute their exact final contents even for a tick count with thousands of digits.

The useful distinction is what repeats. A fixed list of different updates can travel from Python to C++ in one call. A repeating update can instead be composed with itself, doubling the duration each time. Binary powering selects the doubles corresponding to the set bits of the requested count. It already takes only about as many rounds as there are bits in that count, making it a stronger comparison than a loop over individual ticks.

## Preparing many durations

When the same update is queried at many durations, the lab prepares a small table of powers and evaluates the remaining contribution by finite differences. To see why this can work, imagine recording the value of a counter after each block and subtracting successive values. Repeating that subtraction produces a table of higher differences. If a whole level vanishes, the lower levels suffice to predict the counter at any later block.

Here the arithmetic wraps modulo a power of two. The seven counters follow a restricted family of polynomial rules, so their evolution can be tracked with just 63 monomials. For eligible rules a suitable block acts like the identity modulo two. Each doubling makes that statement true for at least one more bit. The code chooses a block size and difference depth so that every omitted term vanishes at the requested precision. It keeps extra bits for intermediate divisions. If both coefficients of the leading two-counter update are even, it uses binary powering instead.

## What the measurements show

A local five-round run evaluated four different 256-bit repetition counts at a time. With 64-bit registers the native binary method took a median 1.557 ms for the four results. The prepared method took 0.183 ms, about 8.5 times faster after preparation. Building that plan cost 0.154 ms. With 256-bit registers the corresponding times were 3.996 and 0.460 ms. The Python implementation also benefits. At 64 bits its binary and prepared times were 102.802 and 0.449 ms.

For 1,024 updates, drawn from 256 different compiled blocks repeated four times in sequence, native calls one by one took 3.482 ms at 64 bits. A single packed call took 0.024 ms after 0.195 ms of packing. This gain comes largely from avoiding repeated trips across the language boundary. Python alone showed no such gain on this example. Its packed loop took 10.092 ms versus 8.073 ms for individual steps.

The timings exclude compilation. Creating the native engine took 392 ms at 64 bits and 541 ms at 256 bits, more than many complete workloads. Reusing an engine matters. These local medians are examples, and the best choice depends on register width and how often the same work recurs.

## Try it locally

Run these commands in this folder with Python 3.9 or newer.

```sh
python3 -B examples.py
python3 -B check.py
python3 -B bench.py --quick --python-only
```

For the optional native comparison, use a little-endian POSIX system and a C++17 compiler with unsigned 128-bit multiplication.

```sh
python3 -B check.py --native
python3 -B bench.py --bits 64 256 --rounds 5 --json
```

The tests compare direct evaluation, composed updates, packed sequences and prepared counts. They include partial machine words, carry propagation and updates where order matters. The benchmark also checks that each backend returns identical results before reporting ratios. See README.md for the allowed update formulas. The result is exact at the chosen bit width. Digits discarded by wraparound cannot be recovered from a narrower run.
