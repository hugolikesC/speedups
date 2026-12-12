# Review pages and offline guide archives

Two applications request results by Git blob ID. A file that appears twice
with identical bytes gets the same ID, regardless of path or revision.
Each application starts its own run. Its evaluator reads immutable bytes
from memory and keeps no previous answers.

Application | Batches | Requests | Distinct IDs | Repeats within batches
---|---:|---:|---:|---:
`n-review-lines` | 10 | 383 | 237 | 72
`n-guide-crc` | 18 | 765 | 156 | 0

A repeat here means a request after the first occurrence of that ID in the
same batch. These are input counts. They say nothing about which answers
remain in a bounded cache.

## What each batch represents

**Review pages.** A history browser displays 25 changed Markdown paths
per page, newest commit first and paths sorted within each commit. Each
row asks for the line counts of the complete old and new files, omitting
absent sides. The 237 rows consist of 91 additions and 146 edits. When a
file changes twice, the intermediate version can appear on both rows.
The evaluator counts LF bytes and adds one for a nonempty unterminated
last line. It does not compute a diff.

**Offline guides.** Each change to `labs/catalog.json` triggers a new ZIP
inventory, oldest revision first. The batch asks for the unsigned CRC-32
of each member's uncompressed bytes in repository path order. It includes
the catalog, `labs/README.md` and each lab's available `README.md` and
`SUMMARY.md`. These inventories grow from 4 to 74 files. Many files recur
across releases, but no ID occurs twice in any one inventory.

## Pinned data

Both applications use the first-parent history of this repository through
`9a7e8c882e0beea5e2231cc3ed834f999b0b9808`. Of 86 commits, 60 touch
the selected files. The Markdown scope includes the root README, direct
Markdown children of `docs/` and `reports/`, the labs index and the two
guide names directly under each lab. Nested lab subdirectories are excluded.

The loader checks a SHA-256 digest of the ordered revisions, paths and
before/after IDs. It reads 255 local blobs totaling 1,635,629 bytes and
checks each Git object ID. Both seeds yield the same historical inputs.
The pagination and archive policy are illustrative applications of those
edits. No user traffic was recorded.

Git reads, identity checks and batch construction precede evaluation. The
application work covers line counts or checksums and excludes rendering,
compression and disk writes. Neither evaluator chooses a cache policy.

## Check

Run from this folder with Python 3.10+ and Git. The first command uses
the surrounding checkout. The second accepts an explicit checkout root.
The third needs no Git history. The optional fourth command rebuilds both
request sequences from the selected paths in all 86 commit trees and
checks the CRCs against ZIP members written in memory.

```sh
python3 -B check.py
python3 -B check.py --repo ../../..
python3 -B check.py --synthetic
python3 -B check.py --trees
```

The full check compares every result with line splitting or a Python
implementation of CRC-32. It verifies both seeds against ordered stream
digests derived independently from commit trees and ZIP member checksums.
The synthetic check includes a deletion, an empty file, a missing ID,
shared bytes and an unterminated line.
