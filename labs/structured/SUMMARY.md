# Group repeating records without expanding their joint period

A meter records a station label and an integer reading. The label changes every 17 rows and cycles through east, west, east and south. The reading changes every 43 rows and cycles through 13, −5 and 4. How much does each station receive over 8,192 rows? The cycles drift against one another, east occupies two slots, and the last cycle is incomplete.

The exact totals are **16,541 east, 8,274 west and 8,142 south**. Starting with an indexed representation, a fresh query took **32.53 µs** of CPU time, including opening the frame and reading both fields. Scanning the same 8,192 materialized Python dictionaries took **474.50 µs**. This is a 14.6× difference on one deliberately regular synthetic table.

## Where the time goes

The encoder first verifies that both patterns reproduce every input cell. It retains the row count, two patterns and their block widths. The 261,476 bytes of minified JSON became a 93-byte indexed frame. Level-6 zlib on the JSON produced 2,718 bytes. These are stored sizes. They do not measure peak memory.

Building the index from the dictionaries took **7.40 ms**. Construction followed by one query took **7.43 ms**, substantially slower than one direct scan. At the measured rates, a build amortizes after about 17 comparable reads if each would otherwise scan all the dictionaries. For a single unchanged question, caching the answer itself is simpler. Parsing the raw bytes on each read cost 2.69 ms including the scan.

## The arithmetic shortcut

Each label block needs the difference between two running totals of the readings. The algorithm adds the running totals at matching boundaries across all cycles in one calculation. A repeated jump in the reading can be expressed as the difference of two clipped linear functions. Summing those functions reduces to an integer lattice sum.

Dividing the stride by the period removes a quadratic term whose sum is known exactly. Reverse both axes of the remaining lattice and exchange them. The denominator becomes the Euclidean remainder, so this repeats only logarithmically many times. A final partial cycle uses one ordinary prefix lookup per boundary. The [derivation](PERIODIC.md) covers signed readings, repeated labels, common divisors and truncation.

## How strong is the comparison?

An optimized control groups nearly aligned cycles using continued-fraction approximations. It sums whole stretches of constant slope. On the small table with the patterns already given, that control took 23.78 µs and the Euclidean calculation took 24.37 µs. The control was slightly faster.

Two **virtual tables** isolate the effect of much longer periods. Both algorithms operated on the same small patterns and widths. No physical rows were generated or read in these tests. The numbers below are measured CPU times for exact computations on those descriptors.

| Logical rows | Block widths | Stride control | Euclidean calculation | Ratio |
|---:|---:|---:|---:|---:|
| 350,012,531 | 10,007 and 13,627 | 66.00 µs | 40.35 µs | 1.64× |
| 6,000,000,125,331 | 1,000,003 and 1,414,213 | 2,321 µs | 86.60 µs | 26.8× |

A less regular 768-row fixture used 16,493 indexed bytes against 150,093 JSON bytes and 24,824 zlib bytes. The index sped up selective reads against reparsing all the JSON, but summing an irregular price field took 88.78 µs against 45.50 µs for a separate JSON array of prices. Full indexed encoding and decoding were both slower than plain JSON.

A [second test](CHALLENGE.md) folds cycles from either column. It beat a fast sum over flat data at all eight reading widths. On a shorter 457-row batch, scanning dictionaries won.

## Reproduce

Use Python 3.10 or later in this directory. The [recorded run](bench.txt) used Python 3.15.3 on Darwin arm64 and seven-trial medians of process CPU time. Machine load and implementation details affect timings.

~~~sh
python3 -B check.py
python3 -B bench.py --clock cpu --trials 7 --rows 768
~~~