# Counting two bytes at once

A file checker needs to count newlines and tabs. The obvious solution calls count twice on each block of bytes. That is a good choice for short strings. For a large file, we can load each block once and tally both symbols in parallel. The interesting question is how much of that gain survives opening files, validating Git objects and returning every answer to a client.

## Where the work went

Split a block into rows of 64 bytes. Make one tiny counter for each column, for each of the two symbols. A match adds one to that column. Because each column sees at most 255 rows before its counters are added to wider totals, even a block made entirely of one symbol cannot overflow. A short final loop handles any remaining bytes. There is no need to know the distribution of the input.

The [implementation](../labs/history/live/next/scan/scan.c) contains a C11 loop and an explicit ARM NEON version. They were close in these tests. That is useful because a compiler can optimize the C loop without our committing to a processor-specific implementation. We also compared two simpler C loops with wide running totals. One looked for both symbols on every iteration and the other made two passes.

## Three different speedups

All figures come from the [measurements](../labs/history/live/next/scan/RESULTS.md) on one Apple Silicon host. First take a 1 MiB log buffer already in memory. The native scanner was 74.2 times as fast as two built-in counts on CPython 3.13.18 and 33.2 times as fast on 3.15.3. In another run against the faster simple C loop the ratios were 14.8 and 14.9. These numbers include the Python wrapper. They exclude building and loading the library. With a 512-byte buffer, direct calls won.

Next, open a 32 MiB log with 37 extra bytes, read in 64 KiB blocks and close the file. The file had already been read. On 3.13 the median fell from 54.32 to 3.51 ms. On 3.15 it fell from 25.16 to 3.47 ms. Against the faster of the two simple C controls in a separate run, the gain was about 3.8 times on both interpreters. Storage latency could easily dominate a first read.

Finally, start a Git worker, deliver eight successive revisions with 32 new 4 MiB files apiece and request complete reports. The worker must fetch and verify one GiB of file contents. On 3.13 the standard chunk reader took 2.198 seconds. Substituting the portable scan brought that to 0.878 seconds, including startup and shutdown. On 3.15 the corresponding figures were 1.556 and 0.886 seconds. The unchanged work now takes much of the time.

## When to leave it out

On a 16-revision history from this project, the portable worker actually lost on 3.13, taking 239 ms versus 226 ms. Delaying library loading until 16 MiB of large objects had arrived helped against the chunk reader by just 7 ms in a fresh comparison. The eager worker was faster still in that same run. The order changed across rounds. A fixed threshold offers no assurance of a net gain.

The [general counter](../labs/history/live/next/scan/pair/README.md) accepts any two byte values. We checked all 65,536 ordered pairs and timed six choices, including one repeated target. Over CSV, file paths, JSON lines, raster data and ordinary text, the default build beat the direct calls on every 64 KiB and 1 MiB buffer and every primed file. It lost on all six 512-byte inputs on both interpreters. The files were generated, and a count of quote or comma bytes tells you nothing about whether a CSV field was quoted correctly.

To decide whether to adopt it, time a full job with the same block size and validation checks on both paths. Pay for loading once per real process. If the whole process lasts only a few milliseconds, that extra cost can swallow the savings. If a long-lived worker scans gigabytes, your trusted local build can serve many requests. Run the [table generator](../labs/history/live/next/scan/tables.py) with `--check` to validate the saved evidence offline. No compiler or Git is required.
