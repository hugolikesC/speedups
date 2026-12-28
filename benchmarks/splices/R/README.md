# Backup report imports

A dashboard displays the number of completed rows in an exported file backup
report. Run `python3 -B check.py` from this directory with Python 3.10 or later.
The example uses the standard library.

`cases(seed)["backup-exports"]` returns `(initial, scan, merge, edits)`.
After the initial report, 60 new runs each replace the entire export. One run
in each group of six arrives with a missing or duplicated row and a later
result awaiting confirmation. Two small patches restore the row sequence and
then record the final outcome. The second offset refers to the corrected
sequence. Across 80 edits there are 60 full refreshes, five insertions, five
deletions and ten row rewrites that change length.

This workload favors a direct scan. A new export changes the run identifier
on every line. A block index has little opportunity to reuse complete pieces
between runs. Both the interrupted run and affected file numbers vary with
the seed.

## Exact answer

Each LF byte completes one row, even an empty row. CR has no special role.
An unterminated suffix contributes zero. For example, `b"a\r\n\nb"` gives 2.
The answer counts physical records, including duplicates and pending statuses.
No parsing or decoding is needed.

A byte belongs to exactly one side of a cut, so LF counts add across every
split. Integer addition is associative and zero is the empty count. This
also covers cuts inside a file name or between CR and LF.

## Direct specialist

`special(initial, scan, merge)` implements this LF rule directly. It holds
the current buffer and integer count. A whole import takes the supplied
immutable bytes as the new buffer and counts LF in one call. The first
partial change copies the surviving ranges and the patch into a bytearray.
Later small changes update that buffer in place where possible.

For an old length of `n`, a removal of `d` bytes and a patch of length `k`,
subtracting the removed count and adding the patch count examines `d + k`
bytes. If more than half the old bytes disappear, the specialist rebuilds
and counts the new buffer instead. The count ranges then cover `n - d + k`
bytes. The tie goes to subtraction. A read returns the stored integer.

These ranges exclude buffer copying, allocation and suffix movement. A tiny
edit can still cost linear time. The engine keeps no edit history or views
of old documents. Rebuilding can temporarily require both versions.

## Checks

The checks replay every edit against full rescans, validate the restored
file sequence and test arbitrary binary data, empty pieces, small exhaustive
edits and interleaved engines. Seeds 1 and 2 use a local random stream.

| Seed | Largest version | All 81 versions | Specialist count ranges |
| ---: | ---: | ---: | ---: |
| 1 | 91,724 | 6,143,137 | 4,611,241 |
| 2 | 91,897 | 6,330,217 | 4,795,125 |

Sizes are in bytes. The last column sums the initial length and
`k + min(d, n - d)` for each edit. It describes work, with no timing claim.
Each generated version has 1,999 to 3,000 rows of 25 to 40 bytes apiece.
