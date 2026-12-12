# When a file is cheaper to inspect than to hash

A folder with a thousand different paths can contain a handful of distinct files. A folder of almost identical reports can have a unique first line in every file. These four generated batches test whether the work saved by recognizing equal inputs pays for finding them. Each operation produces one immutable result per position, including every duplicate, in input order.

## A local comparison

Run `python3 -B check.py --timings --seed 41` with CPython 3.10 or later. These are median process CPU milliseconds for one batch on CPython 3.15.3 on macOS arm64. The direct control uses a list comprehension. The other control builds an empty dictionary for each batch, looks up each key and calls the operation once per distinct key.

| Batch | Items | Keys | Payload bytes | Direct ms | Dictionary ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| o-profiles | 576 | 224 | 458,640 | 1.442 | 0.749 |
| o-endings | 2,048 | 2,048 | 2,360,030 | 0.210 | 1.027 |
| o-previews | 768 | 256 | 156,378 | 1.533 | 0.649 |
| o-tails | 768 | 382 | 1,572,864 | 1.231 | 0.905 |

Each method gets one warm-up and seven measured runs in shuffled pairs. Every run starts with fresh objects. The timer includes building the output list, deriving keys, hashing, comparing, computing results and dropping the dictionary where applicable. Input generation, checking answers and releasing the output list happen outside the timer. The byte counts cover source payloads, including unused buffer capacity, and exclude paths and Python object overhead. All data is synthetic and in memory.

## Why the outcomes differ

The profiles represent three consecutive installation groups of 192 terminals. Eight shared configurations appear 24 times each. Then every terminal gets its own calibration. Finally 24 regional files appear eight times each. A sample from the first group alone would predict far too many hits in the middle. The key is the original file content. To compute a manifest entry, remove one optional UTF-8 byte order mark, convert CRLF and bare CR to LF, then report the byte length, line count and SHA-256 digest of the normalized data. An unterminated last line counts. Paths have no effect. Exact key equality keeps distinct files separate even when their dictionary hashes collide.

The Markdown reports share an inspection checklist, but their report numbers differ. Finding the first LF, checking for a preceding CR and testing the final byte take little work. The width is zero when there is no LF. A full byte key forces a first hash across each new report. That adds a scan of over two megabytes without saving a single call. The dictionary took nearly five times as long as direct evaluation here.

The preview jobs send 128 field notes to several destinations at two display limits. Each pair of note bytes and limit occurs three times. The destination can be ignored. Omitting the limit would mix two distinct renderings. The operation decodes UTF-8, folds whitespace and truncates to 64 or 128 Unicode code points including an ellipsis when needed. It escapes HTML special characters last, so the returned string may be longer. Reuse avoids 512 renderings even though each job is an unhashable list.

The final batch simulates short reads into 2,048-byte buffers. Only 758,528 bytes across the batch are valid. The key copies each valid prefix so unrelated bytes beyond the read cannot affect reuse. The result spans the first through last nonzero byte, with an exclusive end. All 296 zero-filled prefixes yield `None`, which must be distinguishable from a cache miss. A miss here also pays for another slice inside the operation.

The numbers describe these input distributions and this interpreter. They exclude disk access. A dictionary retains keys and results until the batch ends, so the time saved can come with additional memory use. The useful comparison is the cost of matching an item against the computation that a match actually avoids.