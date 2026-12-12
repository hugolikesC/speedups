# Search a repeated document header once

Consider 192 catalog entries. Each starts with the same 16 KiB reference section and ends with a short event record. Looking for a field near the end with Python's `bytes.find` scans the same reference section up to 192 times. `PrefixBatch` keeps one header and an ordered sequence of tails. It returns exactly the first position in each complete document, including -1 for an absent match.

On one local CPython 3.15.3 run, searching for `state=ready` took 2,667.92 microseconds on already assembled documents and 38.74 microseconds on the shared batch. That 68.87× ratio includes the benefit of changing the representation. A stronger baseline already knew the header and searched it just once. It took 58.68 microseconds, narrowing the advantage to 1.51×.

## The hard part is the join

A match can start in the header and finish in the tail. For a pattern of length m, a simple exact solution keeps the last m − 1 units of the header, attaches that edge to each tail and searches the result. This is the stronger baseline. It works well for short patterns but repeats work for long ones.

The implementation first checks whether the last header character could occur at the split. In the common case of a single candidate, it checks the left part once and tests each tail for the required beginning. For long patterns with many possible splits, [crossings.py](crossings.py) groups possible overlap lengths. Within each range the left and right anchors cover the overlap. Repeated anchor hits close enough together must be evenly spaced because the overlapping copies repeat the same block. Intersecting the two sets of spacings gives the valid splits. Each group needs at most one bounded substring search per unresolved tail. An ordinary tail search catches later matches.

On a deliberately repetitive 8,192-byte pattern spanning a 16,384-byte header and short tails, native flat search took 7,237.54 microseconds. The edge baseline took 2,590.08 and the grouped search took 192.55. That is **13.45× faster than the optimized edge baseline** for this stress case. The grouped search had a median absolute deviation of 32.44 microseconds across the nine timed trials. Search remains literal on raw bytes or Unicode code points.

## What setup and memory cost

With the header and tails already available, building the shared batch took 14.56 microseconds versus 158.78 to assemble all rows. In a separate allocation pass generating fresh inputs, the shared representation retained 31,686 Python-tracked bytes versus 3,160,957 for flat rows. This measures live tracked allocations, excluding untracked native memory. Materializing every complete document again gives up much of that saving.

When only complete rows are available, [factor.py](factor.py) can discover shared headers. On four interleaved templates, discovery took 1,003.54 microseconds. One search including discovery took 1,094.94 versus 2,744.75 on flat rows. Reusing the groups brought the search to 101.47. Discovery sorts indices and temporarily needs the original inputs. On short records that cost can outweigh any reuse.

The four-byte header control was slower at 23.74 microseconds versus 19.36 for native search. A hit early in a long header also favored the simple edge baseline, 0.71 versus 0.83 microseconds. The best choice depends on header length, pattern structure and reuse.

## Reproduce the comparison

Run these commands here with Python 3.10 or newer. All inputs are deterministic, synthetic and local.

```sh
python3 -B check.py
python3 -B bench.py --rows 192 --prefix-bytes 16384 --seed 17 --repeat 9 --json
```

[The checks](check.py) compare against joined rows, including 105,276 exhaustive boundary comparisons and 9,096 overlap sets. [The benchmark](bench.py) checks outputs before timing, rotates method order and reports median wall times, median absolute deviations and CPU medians. The numbers above are per batch. Timings vary with the machine and load.
