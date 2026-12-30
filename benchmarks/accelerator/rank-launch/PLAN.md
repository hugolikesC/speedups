# What survives a fresh process?

One file arrives, and a new command must return the right rows. Our in-memory [compiled ranking study](../native-ties/RESULTS.md) leaves out the process, imports and transport. In this study they count. We ask two separate questions.

1. Does the installed general **Native** operation clear 1.10× against the fastest fixed conventional Python control over the 15 labeled files on **each** build? The four controls are Pairs, Scan, Buckets and Inline.
2. Does **Sortfile** clear 1.50× against the fastest fixed Python implementation, including the File extension, and 1.10× against **EagerCLI** on **each** build? The second comparison holds the native runtime and file reader fixed. Requiring both comparisons distinguishes the benefit of changing the whole command from the benefit of deferring tie-breaks inside that command.

Keep every loss. Do not replace either challenger if it misses a target. All results are descriptive observations on one Apple Silicon Mac. These synthetic profiles were specified for this experiment. This study makes no claim of application holdout, representative frequencies or statistical independence between Python builds.

## Input and required output

The 15 [application specifications](inputs/) each supply 24 labels and 12 details. [The generator](make_inputs.py) makes 32,768 lines per file. Seeds start at 492000 for DA, increasing by one. An input line is a canonical signed decimal 64-bit integer, a compact UTF-8 JSON array of two strings, and an opaque identifier of 1 to 40 printable ASCII bytes. Tabs separate fields. Each line ends with LF. Literal controls are escaped in JSON and decoded strings contain only Unicode scalar values. Every third payload uses ASCII JSON escapes for non-ASCII characters. These inputs are trusted.

Order ascending by integer, then by the first decoded string using Python `str.casefold()` with no normalization. Equal keys preserve input order, even when the identifiers differ. Return the requested prefix or all rows, byte for byte including original escapes and line endings. The second string is never a key. A [separate reference](reference.py) checks both strings, punctuation, canonical number spelling, range and identifiers before sorting. The reference runs in the parent, outside the measured interval.

The generator covers unique values, disjoint pairs, 64 repeating keys, one key, a heavy central tie and sparse pairs (one pair per 16 rows). It uses shuffled, increasing and decreasing primary order. The fixed profile list includes full output and limits from 1 through 500. No contender is told a file's distribution. Each receives the format, path and output count only.

## Competitors

| Command | How it finds the answer |
| --- | --- |
| Pairs | A single Python tuple sort parses the JSON pair for every row. |
| Scan | A tuple sort uses CPython's `_json.scanstring` to decode just the first string on every row. |
| Buckets | A Python dictionary groups by the primary callback. Decode labels only in tied groups needed for the output. |
| Inline | The same grouping with the primary field read inside the loop and no primary callback. |
| Portable | `speedups.order.rank_once` from the installed 0.22.0 package. |
| Native | `speedups.order.rank_bundled` from the matching 0.22.0 wheel, with the same two key functions. |
| File | A [specialized CPython extension](scan/README.md) orders byte spans using integer passes and case-folds relevant ties. |
| EagerCLI | The [standalone program](executable/README.md) with `--eager`, folding every first label and fully ordering all positions. |
| Sortfile | The same executable with its default algorithm. It can skip labels outside the required ties. |

The first seven methods share [one driver](rank.py) and the same Python invocation. The Python grouping methods and both package methods use the same first-string scanner as Scan. The package methods receive an exact tuple, and its construction counts. File receives the complete bytes. The standalone program reads the file itself. Its Unicode folding table is generated before timing from the corresponding CPython build. Build time, installation and deployment are outside this question. The trusted implementations can do different amounts of validation. No one should rely on malformed files being rejected.

## Separate counterexample

Recreate the [conference staffing job](../ties/cases/confirmation/Z.py) from the earlier study with its original 4,096 rows and seed 604526. Write each row as room, talk identifier and a JSON object separated by tabs. Within each room larger combined confirmed and waiting counts come first. Ask for 409 rows (the original request), 512 (one whole room) and 513 (touching a second room). The independent answer sorts complete rows by room and negative total. Run the first six methods on this different format. Scan uses two stable sorts here, first on demand then room. All six compute demand with the same JSON routine. The three format-specific commands have no entry. Report these separately from the two primary questions.

## Clock, schedule and reporting

Freeze source and executable identities, input sizes and hashes, reference sizes and hashes, and all schedules before timing. A separate rehearsal compares full stdout once per job and method and records no time. Run the 3.15 trial before 3.13. Use a new child process for every observation. For Python run the matching clean wheel environment with `-IB`. Standard package imports and any previously compiled bytecode may be warm. Each child starts without any saved answer or shared process.

Start `perf_counter_ns` just before `subprocess.run`. Stop when it returns after the child has exited and both pipes have drained. Include process startup, imports, file reading, key work, selection, writing, pipe transfer and exit. Require status zero, empty stderr and exact stdout for every measured run. File generation, oracle computation, checking returned bytes and dropping the captured result are outside the timer. The input is written immediately before a job, and the OS, file cache and hardware may remain warm. This measures fresh process launches with warm files. It does not establish cold-disk, first-install or reboot latency.

For zero-based job number `j` shuffle the methods once with `random.Random(150310 + j)`. Use all cyclic rotations of that order, then all rotations of its reversal. Each method occupies each position twice per job. This gives 18 observations per labeled job and method, 12 per room request and method, 2,646 measured launches per build. Use one dedicated benchmark session at a time with reduced process priority. Record every duration in nanoseconds with the job's verified output digest. An interrupted run yields no complete record and must be disclosed.

Report the median for each job and method, the sum of those medians and the number of individual wins. No trimming or best-of-run times. Ratios use unrounded sums with the comparison time as numerator and the named contender's time as denominator. Higher than one favors the contender. The fastest fixed method is chosen by the smallest sum in the stated control set. An optional hindsight comparison picks the lowest control median per file after measuring, with zero cost for selection. All and prefix subtotals remain descriptive.
