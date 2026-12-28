# Static project paths

Test the complete cost of answering local Markdown links against a static project tree. Compare four fresh checkers in two separate tasks. All paths use POSIX semantics. For a canonical absolute project root and a page's absolute directory, the reference is

~~~python
target = (base / decoded_relative).resolve()
answer = target.is_relative_to(root) and target.exists()
~~~

A successful directory counts. A link outside the tree fails even if the file exists. Follow symbolic links before interpreting subsequent parent components. Use the running interpreter's default resolution of missing names. The directory tree, permissions and link destinations must stay fixed throughout each pass.

## Fixed inputs

| Stage | Public commit in the speedups repository | Regular files | Pages | Local links | Distinct base and text pairs |
|---|---|---:|---:|---:|---:|
| Early | 7dcd5d357cf0e5ba598617a386a899664e44ed0a | 646 | 134 | 706 | 579 |
| Middle | 5b33905679d788483e90c11cb14e45f6034b2053 | 2,674 | 718 | 3,862 | 2,429 |
| Late | 04fff454477712fb114aefa1ddb41d044ab47a67 | 5,619 | 1,725 | 5,610 | 3,749 |

Choose these public revisions for different tree sizes. They share one history. Rebuild the tracked regular-file names and parent directories from git ls-tree. Restore Markdown contents from git archive, checking the bytes against the Git blob IDs. Every other file is an empty placeholder. These workloads only test existence for such files. No linked target content is opened by the checker. All three original inventories contain regular files only. Ignore timestamps, executable bits and untracked files. Input enrollment includes ordered-label, tree, count and answer digests in fixtures.py. Absolute temporary directory names are excluded. Record their depth and byte length, which can affect path costs.

Add three fixed synthetic stresses. Sparse asks about one data file and one directory in a set of 1,024 files. Hot points 2,048 different section labels to one decoded local target. Missing asks for 1,024 different unpublished files, half under existing directories and half under nonexistent directories. Continue through all missing targets. These stresses have no weight in the historical totals.

## Methods

- **Normal** applies the reference above to every request.
- **Memo** puts functools.cache around Normal for the duration of a pass, keyed by the absolute base and decoded relative spelling.
- **Prefix** also memoizes full requests. It resolves each base strictly once and caches each newly visited physical component using os.lstat. It preserves missing spellings so a following parent component can return to an existing file or directory. An ordinary component with a cached answer has the same status throughout a static pass. Parent steps remove one physical component. They can lead to an unrecorded path only on the already verified chain of base ancestors. On encountering a symlink, an unresolved base or a non-routine lookup error it delegates the entire query to Normal. It checks a directory boundary after the root name.
- **Index** constructs the package PathIndex with the canonical root and uses its contains method unchanged.

These are generic methods with no application-specific hints or precomputed hit lists. Release each checker after its one pass. The caches belong to that pass. In particular Memo and Prefix may grow with distinct requests and path components. The experiment measures elapsed time and makes no peak-memory comparison.

## What the clock covers

**Inventory** receives the complete ordered sequence of absolute bases and decoded relative names. Form fresh Path objects and copy text before the clock to avoid reusing hashes primed by other methods. Include checker construction, all lookups, tuple construction and synchronous release. Hold the full answer tuple past the clock. Check its length, order, equality and exact Boolean types outside the clock.

**Pages** includes the same work, plus directory discovery, sorting, UTF-8 reading, Markdown extraction, percent decoding and base construction on every pass. Use the local-link loop in tools/verify.py documents() as the definition. Search reports, docs, labs, benchmarks, examples, tools and speedups recursively, then root pages only. Skip pages with a hidden component. Sort the page paths within each group to fix the otherwise filesystem-dependent iteration order. Keep the same regular expression, original matched labels, colon exclusion before decoding, fragment handling and unquote semantics. Answer every occurrence, including duplicates. The extractor is a narrow convention, with no claim of parsing all Markdown. Omit the distinct summary length and index checks. Invalid answers fail the study. An expected missing target is a valid false answer.

Exclude Git, fixture creation, reference computation, enrollment checks, imports, process startup, reporting and output verification. The page cache and other system caches can be warm. A temporary tree's depth, platform name lookup, filesystem normalization and interpreter version can change the outcomes.

## Design

Use one host, CPython 3.13 and 3.15, hash seed 280173, no site initialization or bytecode writes. Run one benchmark process at a time. For each tree, run Inventory then Pages. Before each stage force a full garbage collection and run one unscored pass per method. Then use two blocks of four passes. In each independently keyed method permutation, rotate offsets 0, 1, 3, 2 modulo four. Each method appears twice in each position and each directed adjacency occurs twice across the eight measured rounds. Run a young-generation collection outside the clock before each measured pass. Automatic collection stays enabled. Measure with perf_counter_ns.

Show every tree and both stages. Use the median of the eight whole-pass durations per method. Use the sum of the three historical medians as the aggregate, with one fixed comparator across those three trees. Also report whether Index beats the best individual control per tree. Compute all strict wins on exact twice-medians. No significance, universal speed or independent-project claim. Any control or Index disagreement, metadata drift or broken source pin aborts that run.
