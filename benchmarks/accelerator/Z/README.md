# Source browser index refresh badges

A local source browser displays a badge beside every symbol match. The badge
estimates the amount of source data the indexer would reread for the containing
file. Several symbols from one file have the same cost, even if matches from
other files appear between them. Each refresh must return one integer per row
in display order. All file metadata here is synthetic.

## Meaning of a refresh

There are 1 to 21 files numbered from zero without gaps. Each row contains a
file number. File i has six fields with suffix `_i`, using the decimal number
for i. The local revision is `rev`, the indexed revision is `indexed` and the
parser version used for that index is `schema`. The current file length is
`size` in bytes. The latest edit covers the half-open interval from `lo` to
`hi` in the current file, with 0 ≤ lo ≤ hi ≤ size. Shared fields record the
required `parser` version and the context `radius` in bytes. All values are
nonnegative integers below 2**63 except that an absent index has `indexed`
equal to −1. These constraints hold after applying the entire batch of
absolute replacements for each frame.

* A missing index or a different parser version requires the full file.
* Otherwise equal revisions give score −1, meaning current.
* If the local revision is exactly one ahead, expand the edit by the radius
  at each end and clip to the file. The score is that interval's length.
* Any other revision gap requires the full file, including after a rollback.

This models an indexer with one saved edit range. It estimates read volume
only. The badge is 0 for current, then 1 through 4 for byte counts up to
4096, up to 65536, up to 262144 and above 262144 respectively. A stale empty
file still has a job. For example, the edit from 5 to 4086 in a long file
with radius 10 expands to the first 4096 bytes. Increasing the radius to 11
changes every match for that file from badge 1 to badge 2.

## Workloads

The ordinary pane usually stays on five files while one is edited and
indexed. Three rebuilds each switch the entire pane for two frames to a
different five-file package. Some index completions arrive after the user
has switched back. The adverse pane mixes all twenty files in a new order
on every refresh, with frequent replacements, edits and completions.
Shared parser and context settings also change. A completion can refer to
the parser in use just before an upgrade.

## Specialist and reusable shortcut

At the start of each job the specialist binds field names to columns of
file records. All files start dirty. An actual change to a local field marks
its file dirty. A shared change marks all files dirty. After applying the
batch it recomputes a badge only for a dirty file present in the pane.
An invisible file stays dirty until needed. A clean file has seen no changes
to any possible input since evaluation, so its badge is still exact.

The ordered file numbers fit in a byte string. A 256-entry translation table
maps each number to its latest badge. Translation and conversion to a tuple
restore every duplicate in place. If the row sequence is equal and no
visible badge changed, the previous immutable tuple is already the full
answer. This holds even if an edit changed a raw score within one size class.
A new sequence always triggers translation. Earlier tuples never refer to
the mutable table.

A general runtime could retain the last ordered key sequence and its
distinct keys, then separate invalidation of computations from rebuilding
the output. Track fields read during each pure evaluation, replace that
dependency set on reevaluation and compare the final projected values for
dirty visible keys. With equal keys in equal order and equal projections,
reuse the previous answer. Compact keys and results allow byte translation.
Larger domains can use a per-view dictionary and gather by slot, at the
cost of constructing and maintaining that mapping.

## Costs and checks

For seed 1 the ordinary stream has 5398 symbol rows and 180 distinct
file and frame pairs. The adverse stream has 5172 rows and 640 such pairs.
These counts bound how many evaluations remain after grouping identical
keys within each frame. They omit setup, change handling and output work.
The specialist scans the file flags each frame and may search the row bytes
once per dirty file. This depends on the small file limit. Shared changes
also invalidate some files whose current branch ignores the changed field.
Reordering incurs linear conversion and output work, even if all badges
are unchanged. For many distinct files a single pass building a visible
set may be preferable.

Run `python3 -B check.py` for seeds 1 and 2. The checks compare every row
against fresh callback evaluation, reverse field and row order, replay
prefixes and check retained answers. Hand cases cover a hidden file,
threshold crossings, empty files, rollback, clipping and integer limits.
