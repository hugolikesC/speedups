# Find records without storing every line position

Suppose you need the last 128 lines of a log, or a handful of widely
separated records from a large file. Reading and splitting the whole
file can take more time and memory than the requested data warrants.
This module offers two ways to limit that work. For one tail request,
it reads backward from the end and stops once it has enough complete
records. For repeated requests it can build a compact map of the file.

The map stores one cumulative delimiter count per 4,096 bytes. To find
record 50,000, search those counts for the page where its boundary falls,
then inspect just that page. At the default spacing the index needs
2 MiB per GiB of input for a one-byte delimiter. It costs the same
whether the pages hold two very long records or hundreds of short ones.
A dense index that stores every position is quicker to query, but its
size grows with the number of records.

## What the comparison showed

On an arm64 Mac we generated an 8 MiB binary file containing 87,487
newline-delimited records. The final record had no terminating newline.
Each of 12 batches requested eight random ranges. The compact index
needed 16,384 bytes of packed counts, compared with 699,904 bytes for
the dense offsets. These figures describe index entries alone. The
worker processes also needed an interpreter, temporary buffers and space
for the returned bytes.

With the optional native library already loaded, building the compact
index and reading the 12 batches took a median 1.800 milliseconds, versus
2.241 milliseconds for the dense native baseline. A standard Python
version of the compact index took 3.748 milliseconds. Splitting and
retaining every payload in Python took 6.388 milliseconds overall and
used roughly 19 MiB of traced allocations at peak.

There is a clear tradeoff. After both native indexes had been built,
the dense version handled the batches in 0.096 milliseconds compared
with 0.604 milliseconds for the compact version. A separate 96-batch run
with a final newline gave the dense native approach the overall lead,
3.072 milliseconds including construction versus 4.517 milliseconds.
Choose according to memory and how often the file will be queried.

For a single 128-record tail, the native backward scan took about 25
microseconds versus 39 for a reverse chunk reader using Python's rsplit.
The plain Python scan took about 45 microseconds. These are warm-cache
measurements on a shared machine. Building and first loading the optional
C library took several seconds on the first run, dwarfing a single query.
The default Python interface needs no compiler.

## Exactly which bytes come back

Records retain their terminating delimiter. Consecutive delimiters preserve
empty payloads, a final delimiter produces no extra record, and an empty
file contains no records. Ranges are zero-based and exclude the stopping
index. Negative indices count from the end. No decoding or newline
conversion takes place.

A multi-byte delimiter can cross a page boundary or overlap itself.
The program follows left-to-right, non-overlapping matches and records
how many bytes the preceding page already consumed. That case uses a
forward index even for tails. The source should stay unchanged while
it is open. This tool handles regular uncompressed files and has no
special rules for quoted CSV fields.

## Reproduce it

Use Python 3.9 or later on a POSIX system. From this directory run the
following commands. The last two use a local C11 compiler.

```sh
python3 check.py --python-only
python3 bench.py --report benchmark.json
python3 check.py
python3 bench.py --json > local-results.json
```

The checks include binary data, long records, overlapping delimiters,
short writes and comparisons against an independent split of the input.
The benchmark checks a hash of every output before reporting any timings.
See [README.md](README.md) for file selection commands, the streaming
API, complete timings and the longer reuse experiment.
