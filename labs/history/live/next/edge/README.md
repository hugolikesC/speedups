# Synthetic limits for a live Git reader

These three histories stress directory parsing, per-object communication
and large transfers separately. They contain generated data only. Each
uses eight consecutive commits on `main`. Every request changes the result
of both the line-count and the Python-outline check.

| Case | Regular Python files per revision | Changes after initial fill | Distinct trees per revision, including root |
|---|---:|---|---:|
| `metadata` | 3 | One Python file and one of 20,000 JSON files | 2 |
| `directories` | 3 | One Python file and all 1,024 telemetry records | 4,114 |
| `transfer` | 32 | All 32 Python files at 4 MiB each | 9 |

- **Metadata.** Each catalog asset has a distinct number. Updating one
  record changes the ID of the directory containing all 20,000 names.
  Almost all paths are irrelevant to the Python checks.
- **Directories.** The telemetry tree has 16 sites and 64 nodes per site.
  Each node has its own `reports/daily/current/sample.tsv`. Node and
  revision numbers make every leaf distinct. Counting the root, telemetry,
  sites and four directories per node gives `1 + 1 + 16 + 4 × 1024` trees.
  All change at every step. In both metadata cases `base.py` and `unit.py`
  stay fixed. A third file changes its function name and line count.
- **Transfer.** Eight directories each hold four files. Each has a 256-byte
  header with one changing function and a varying number of comment lines,
  then repeated 128-byte comment lines. All 256 blob IDs differ. The history
  has exactly 1 GiB of highly compressible source and small answers.
  The generator sends blocks of at most 64 KiB to `git fast-import` with
  `--depth=0 --big-file-threshold=65536`. It never assembles a full file,
  writes a raw import stream to disk or checks out a worktree. Git writes
  a compressed pack. A consumer can still buffer many large bodies at once.

## Use

With Python 3.10+ and Git 2.29+, call `generate.create(root, case)` where
`root` is a new or empty directory and `case` belongs to `generate.CASES`.
The result is a list of eight full lowercase SHA-1 commit IDs, oldest first.
The caller owns the bare repository and chooses when to remove it. Fixed
timestamps, identity, paths, parent marks and contents make the object IDs
independent of the temporary directory. No network or external data is used.

Run `python3 -B check.py` here for **reduced fixtures only**. It creates
each case twice in temporary directories, checks the exact parent chains
and packed storage, and compares line counts and parsed function names.
The reduced test uses 23 catalog assets, 67 telemetry nodes and five
66 KiB Python files in the respective cases. It does not start either
benchmark worker. These cases are deliberately synthetic. Losses or wins
can reflect process launches, hashing, data buffering and Git object layout
as well as the cost of traversing trees.
