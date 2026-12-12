# Run pure checks once per changed Git blob

A code browser can count lines or collect Python declarations for many revisions. Repeated work has two sources. The same file content appears in multiple places, and a full directory listing repeats unchanged paths. This lab measures the effect of removing each cost.

A [second comparison with three Git processes per method](strong/README.md) isolates the effect of skipping unchanged paths after both methods share repeated work and batch their Git calls. This gave 1.095× for Python outlines on the same 16 revisions and 1.022× in an earlier history with more change.

If revisions arrive one at a time, the [command-line tool](restart/README.md) saves results for just the latest tree. Its [separate comparison](restart/RESULTS.md) includes Python startup, previous result lookup, cache writes and JSON output for every revision.

For a caller that can stay open, the [live worker](live/README.md) reads one commit ID, writes the complete answer and waits for the next request. The [live comparison](live/RESULTS.md) gives two methods the same past information and compares them with disk reuse and the batch.

## Run locally

Use Python 3.10 or newer from this folder. The standard library is sufficient for the synthetic histories and the saved report.

```sh
python3 -B check.py
python3 -B bench.py --quick --rounds 3
python3 -B bench.py --report results.json
```

For the real case, provide a local Git checkout containing all 16 commits in [git_history.py](git_history.py). If the lab is two directories below that checkout, use the following commands. Otherwise replace `../..` with its root.

```sh
python3 -B check.py --history ../..
python3 -B bench.py --history ../.. --json > local.json
python3 -B bench.py --report local.json
```

The Git run verifies the first-parent chain ending at `7dcd5d357cf0e5ba598617a386a899664e44ed0a`. It requires the objects on disk. It never checks out revisions, runs archived code, or fetches missing objects. A downloaded ZIP or a shallow clone may lack this history. In that case use the standalone commands above.

## What is measured

Every plan returns the same mapping from each revision to every selected path and its check result. Mappings compare by key and value. Iteration order across paths is unspecified. Only regular tracked files ending in `.py` count, including executable files. Paths stay as bytes. Symlinks and submodules are excluded.

| Plan | Enumeration | Check invocations |
|---|---|---|
| `full` | List every tree | Once per path in every revision |
| `memo` | List every tree | Once per distinct blob ID |
| `diff_each` | List the first tree, run a separate diff for each transition | Once per distinct blob ID |
| `diff` | List the first tree, batch all transitions in one diff process | Once per distinct blob ID |

All Git plans stream requested blobs through a single `git cat-file --batch` process per run. Even the full baseline avoids a process per file. The two diff plans use `git diff-tree` with rename detection disabled. A move becomes a deletion plus an addition. A reverted or moved blob can reuse its earlier result. Comparing `diff_each` with `diff` isolates the effect of grouping transitions. Comparing either with `memo` tests how much full enumeration costs after content reuse.

Each timer starts before source construction. It includes revision verification, subprocesses, tree or diff parsing, an ID-only temporary file, blob transfer, checks, cache setup and complete result materialization. The process running Python is already warm. Sample generation, reading the Git version, collection before each trial and output verification are outside the timer. Each method gets one warmup and five timed rounds by default. Method order is shuffled each round. Every measured map is compared with full recomputation. The [raw data](results.json) retain nanoseconds, order and work counts. The [summary](SUMMARY.md) discusses wins and losses.

The synthetic cases use preexisting immutable snapshots and content IDs, with new plan state each run. One case has one snapshot. The others change one, half or all paths per transition. Diff discovery scans the in-memory maps inside the timer. There is no subprocess to batch, so only one diff plan appears in synthetic timings. Input generation and creating the repository of fixture objects are excluded, just as creating the Git history is excluded.

## Reuse the code

```python
from git_history import History
from incremental import evaluate, lines

report = evaluate(History("../.."), lines, "diff")
print(report.stats)
```

Replace `lines` with a pure function of bytes returning an immutable value. The provided `lines` reports bytes, LF-delimited physical lines including an unterminated final line, and tabs. The `structure` check parses with `ast.parse`, returning a top-level statement count and the names, kinds and lines of classes and functions. Syntax errors become data. Other failures propagate. No code in the recorded blobs is imported or executed.

**Correctness depends on trusted identities.** A blob ID must designate exactly one byte string for the entire run. The tool relies on Git's object store and does not independently rehash it. Reuse applies only when path, mode, project configuration, neighbors, time and external state do not affect the check. A persistent cache would also need to distinguish check versions, interpreter versions and relevant settings. This lab discards all reusable state between runs.

The first tree supplies the initial mapping. Each ordered change either removes a previously selected path or assigns the new object's result. Other paths keep their previous values. Induction gives the same maps as fresh enumeration, including empty transitions. [check.py](check.py) covers edits, copies, renames, deletions, reversions, unusual path bytes, mode changes, malformed records and 37 generated histories. With Git enabled it also compares the actual bytes at every revision and path.

The output retains a dictionary per revision with entries for all paths. The cache holds one summary per distinct content ID. Full enumeration also retains all tree maps. Diff plans store the first tree and its edits. Blob bodies stream one at a time during benchmarking, plus parser workspace. The optional byte-for-byte check deliberately retains all file bytes. Long histories may need a streaming output interface or a bounded cache with recomputation.
