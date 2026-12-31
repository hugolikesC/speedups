# Frozen comparison for one-shot tree joins

## What changes hands

We want to count selections and sum products without expanding all matches. The [contract and tests](README.md) specify the operation. There is no history of earlier requests or data-dependent preparation carried across commands. We chose fixed methods using the first 24 application generators. The unexamined second set of 24 generators was written to the same interface, in different domains. Its authors knew the goal and generator constraints. This tests transfer beyond the development set. It is neither an independent replication nor a random sample of production traffic.

The SHA-256 of the manifest of 72 reserved files is `aa7e32b21379fe12bd3345eaae32bf6678675891d48507749aee2739b39564e5`. For each generator folder in ascending ASCII order use its three files in ascending filename order. For each write a lowercase SHA-256 of the raw file, two spaces, the folder name, a slash, the filename and LF. The three files are README.md, check.py and workload.py. Compare this value before opening the sources for integration. Keep a record of any necessary fixes.

## How we chose the methods

[Development program](develop.py) · [Raw readings](measurements/development.jsonl)

On the first 24 generators we tried size parameters 32, 2,048 and 8,192. Three randomized rounds per file timed all 25 implementations for 5,400 observations. Select the lowest sum of file medians **within** each category. Python ran in memory, SQL included new SQLite tables and inserts, and the compiled commands ran as processes with file input. These boundaries make comparisons **between** categories in this phase inappropriate. The repeated trials can benefit from a warm interpreter or files. Run `python3 -IBS -bb develop.py measurements/development.jsonl` to see all sums in milliseconds.

| Method set | Selection | Sum in ms | Runner-up | Sum in ms |
| --- | --- | ---: | --- | ---: |
| 12 exact Python functions | [BD](python/BD/candidate.py) | 61.016 | AM | 64.469 |
| 4 SQLite statements | [BO](sql/BO/candidate.py) | 2,396.357 | BQ | 2,399.704 |
| 8 compiled reductions | [CR](native/CR/candidate.rs) | 697.758 | CJ | 709.473 |

The [indexed enumerator](native/enumerate.rs) took 850.708 ms. Like CR it uses the same checked Rust reader and output encoder. It builds indexes from the leaves up, drops rows without a completing subtree and streams combinations into their group. It visits all complete matches and stores no expanded result. It is the main control. The [ordinary SQL join](sql/BJ/candidate.py) remains a second direct comparison. The SQL selection difference is small. No claim about true rank follows from this screen.

## Confirmation

* Use all 24 familiar generators in the order given by APPS in [reference.py](reference.py) and all 24 reserved ones in the order given by ALL. For each set use size parameters 16, 1,024 and 8,192. With zero-based position i in its own list and size n, use seed 4,628,903 + 19n + i for the first and 5,628,903 + 19n + i for the reserved set.
* Add a separate controlled fanout series. One root row of weight 2 has four child tables of equal length d, all matching the same key. Use d = 1, 4, 8, 16, 32, 48 and 64. Cycle the child weights 1, 0, −1, 2. Check the closed form as well as the independent calculation. The largest case has 16,777,216 matches. These constructed extremes are always reported separately.
* For each input compare CR, ENUM, BD, BO and BJ. Use the same file for every command. Both SQLite competitors create an in-memory database, load the rows, execute the statement and close the connection. SQLite may choose automatic indexes. No tables or indexes persist. The table count, join predicates and weights come from the file, not an application-specific query script.
* Measure five launches per method on every file in shuffled complete blocks. Reverse the file order and method order of each file in a second pass. Use CPython 3.13 and then 3.15 for the Python runners, keeping the native executable fixed. Pin the two orders in [confirm.py](confirm.py). Check all outputs byte for byte against the exact reference. Reject wrong answers. Record any jobs with failures, excessive arithmetic bounds or impractical runtimes. Do not impute timing gains for them.
* Start immediately before invoking the child and stop when the full output has been collected and the child has exited. Include launch, imports, input reading, decoding, planning, calculations, writing the answer and shutdown. Exclude installation, building executables, generation of input files, verifying the answers and the parent's orchestration. "First" refers to a new process and a new job, with no application cache. It does not imply cold filesystem pages, a cold OS, time to convert an existing database or an empty machine.
* Report ratios of sums of per-job medians, plus wins, ties and losses. Show the familiar and reserved sets separately by size. The primary comparison is ENUM divided by CR on all 72 reserved jobs. A broad twofold gain needs at least 2× in both passes on that set and on each of the three reserved sizes, with no job slower by more than 10% in either pass. Keep slower jobs visible. A manual or tuned competitor can still win. The task has a restricted algebra and cannot establish a universal speedup.
