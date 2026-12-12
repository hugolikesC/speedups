# Publishing events for a multilingual exhibition guide

`records.cases(seed)["guide-build-events"]` returns a list of flat Python
dictionaries in event order. The guide, copy, asset names and jobs are
fictional. The generator uses no files, network services or actual process
identifiers.

Four exhibition sections go through two revisions in English, French,
Japanese and Arabic. Each job imports the copy, prepares a poster, renders
the pages and stages search entries. A stale poster reference blocks one
second revision. Its four temporary pages are discarded together. The
previous section remains live until the retry succeeds.

## Why the keys change

The queue and release controller put `seq`, `job`, `tag` and `process` first.
Other workers send their own metadata first and the relay appends these
four fields. Source columns use local names and a second importer supplies
them in reverse order. The two French labels `Résumé` and `Résumé` can look
similar. The second importer represents both accented letters with a base
letter followed by U+0301.

The release manifest adds one byte count per language in completion order.
The live inventory uses a relative path as the key for each published page.
Its totals count UTF-8 bytes of the HTML alone. The following table gives
the separate size of the complete JSON event stream.

| Seed | Events | Fields | Tags | Non-ASCII events | JSON bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 244 | 2,596 | 19 | 103 | 54,945 |
| 2 | 244 | 2,596 | 18 | 104 | 54,967 |

Each run uses 118 distinct keys, 23 key sets and 37 key orders. Every
adjacent pair differs by 8–25 names counting additions and removals
together. Values include empty text, explicit nulls, booleans, signed byte
deltas, quoted markup, line breaks, tabs and supplementary Unicode.

## Verification

Run the standalone checks with Python 3.10 or later.

```sh
python3 -B -bb check.py
```

For each record the reference is compact UTF-8 JSON in insertion order,
without a trailing newline. The checker compares ordered pairs and exact
value types, regenerates both seeds, checks independence between runs and
reconciles all staged and live page sizes through the failed job and retry.
This is a synthetic input generator for testing a writer. It supplies no
writer implementation or runtime measurements.
