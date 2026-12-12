# Search a repeated document header once

Consider 192 catalog entries. Each starts with the same 16 KiB reference section and ends with a short event record. Looking for a field near the end with Python's `bytes.find` can scan the reference section 192 times. `PrefixBatch` keeps one header and an ordered sequence of tails. It returns the first position in each complete document, including −1 for a missing match.

On a CPython 3.15.3 run, searching for `state=ready` took 2,667.92 microseconds on assembled documents and 38.74 on the shared batch. That 68.87× ratio includes the benefit of changing the representation. A stronger baseline already knew the header and searched it just once. It took 58.68 microseconds, narrowing the advantage to 1.51×.

## The hard part is the join

A match can start in the header and finish in the tail. For a pattern of length m, the stronger baseline keeps the last m − 1 units of the header, attaches that edge to each tail and searches the result. This works well for short patterns but repeats work for long ones.

The implementation checks where the final header character could occur in the pattern. With one possible split, it checks the left part once and tests each tail for the required beginning. For long patterns with many possible splits, [crossings.py](crossings.py) groups valid overlap lengths into arithmetic progressions. Within a span no longer than an anchor, its match starts are equally spaced. Intersecting the progressions from two anchors gives the valid splits in each range. Each group needs at most one bounded substring search per unresolved tail. A tail search catches later matches.

On an 8,192-byte pattern spanning a periodic header and short tails, flat search took 7,237.54 microseconds, the edge baseline 2,590.08 and grouped search 192.55. This is **13.45× faster than the edge baseline** on a stress case with just 12 distinct tails among 192 rows. The four-byte header control favored native search at 19.36 versus 23.74 microseconds.

## What setup costs

With the parts available, building the batch took 14.56 microseconds versus 158.78 to assemble all rows. A separate allocation pass generating fresh inputs measured 31,686 retained Python-tracked bytes for the shared batch and 3,160,957 for flat rows. This excludes untracked native memory. Materializing all rows again gives up much of that saving.

When only complete rows are available, [factor.py](factor.py) can discover shared headers. On four interleaved templates, discovery took 1,003.54 microseconds. One search including discovery took 1,094.94 versus 2,744.75 on flat rows. Reusing the groups brought the search to 101.47. Discovery sorts indices and temporarily needs the original inputs.

## When matches are rare

A [second experiment](CHALLENGE.md) concatenated the tails into one extra buffer. Every match outside the header must end with a known suffix inside one tail. Searching the buffer for this suffix lets the algorithm skip rows. It checks each candidate against the original boundaries to reject false matches between neighboring tails.

On 3,072 synthetic parcel records, 16 mixed queries including setup took 1,227.39 microseconds with this index, 1,542.03 with one offset per 16 rows and 3,377.08 with `PrefixBatch`. For four frequent fields on the same records, `PrefixBatch` won at 633.18 versus 790.61 for the index. On 192 rows with a three-byte header, direct search including assembly won at 33.99 microseconds. Selectivity and reuse determine whether the extra buffer pays off.

## Reproduce the comparison

Run here with Python 3.10 or newer. Inputs are deterministic and local. The first benchmark reports medians over nine trials. The second shuffles method order over five rounds. Both verify answers before timing. Timings depend on the machine and load.

```sh
python3 -B check.py
python3 -B bench.py --rows 192 --prefix-bytes 16384 --seed 17 --repeat 9 --json
python3 -B challenge.py
python3 -B challenge.py --sweep
```