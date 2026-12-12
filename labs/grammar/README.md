# Search repeated byte records without expanding them

This folder contains standalone Python 3.10+ tools for lossless compression, indexed reads and overlapping dictionary search. They accept arbitrary byte strings and preserve order, duplicates, empty records and line endings. All examples run locally with the standard library. The [measured results](SUMMARY.md) include setup costs and workloads where compression slows a query.

## Try it

Run these commands in this directory.

~~~sh
python3 -B check.py
python3 -B bench.py
python3 -B archive.py pack sample.txt - --codec prefix | python3 -B archive.py count - --by-pattern north level
python3 -B archive.py pack sample.txt - --codec phrases --records file | python3 -B archive.py unpack - - | cmp sample.txt -
~~~

The count command prints **[4, 6]**. The last command checks every byte after a round trip. The optional shell utility cmp exits silently on equality. Running the Python files with a path to this folder also works from another directory.

## Choose a representation

| Workload | Choice | What it does |
|---|---|---|
| A compact archive with indexed reads | front | Chooses literal, repeat or sorted dictionary storage per block, with optional compression. Add --reverse when suffixes repeat. |
| Many records start with shared text | prefix | Stores a compressed radix tree. Lookup, prefix selection and substring filtering return original record indices. Dictionary counts process each distinct nonempty byte prefix once. |
| Identical lines or fixed-width binary chunks recur in different contexts | phrases | Interns chunks and their concatenations in a binary grammar. Reads can select a subrange of a large record. |
| Large common spans move within records | shared | Samples exact anchors in one reference record and joins shared subtrees for matched intervals. Unmatched bytes stay literal. Uses the phrases reader. |
| Known runs of a repeated word | phrases.encode_runs | Builds powers by doubling, without constructing the repeated strings first. |

The command line defaults to **front** and line records, retaining line endings. Pass --records file for one record or --records 4096 for blocks of up to 4,096 bytes. For phrases, --width N changes the internal pieces to N-byte chunks. Record boundaries matter for search. To find matches spanning newlines, treat the file as one record. Separately encoded records never share matches.

~~~sh
python3 -B archive.py pack sample.txt sample.pfx --codec prefix
python3 -B archive.py info sample.pfx
python3 -B archive.py unpack sample.pfx - --record 2
python3 -B archive.py count sample.pfx --hex 6c6576656c
python3 -B archive.py unpack sample.pfx restored.txt
~~~

A dash denotes standard input or output. Output files are created exclusively. Use a new filename for another run. Indices start at zero and negative indices count from the end. Plain search arguments use UTF-8. The --hex option accepts arbitrary bytes. The CLI reads its entire input into memory. Unpacking defaults to at most 64 MiB of output, adjustable with --max-output in bytes. A failed extraction to a new regular file removes its partial output. Standard output can already contain bytes when an error occurs.

## Use the Python API

This example runs in this directory. From its parent use the same module names via the grammar package.

~~~python
import histogram, phrases, prefix
from matcher import Matcher
from matcher_sync import SharedLiterals

rows = [b"prefix/ababa", b"prefix/aba", b"prefix/ababa", b""]
m = Matcher([b"aba", b"ba", b"aba"])
tree = prefix.Archive(prefix.encode(rows))
assert list(tree) == rows
assert tree.lookup(rows[0]) == [0, 2]
assert tree.starts(b"prefix/") == [0, 1, 2]
assert tree.contains(b"abab") == [0, 2]
assert tree.counts(m) == [6, 3, 6, 0]
assert histogram.counts(tree, m) == [5, 5, 5]

dag = phrases.Archive(phrases.encode_shared(rows, minimum=6))
assert dag.count(m) == 15
assert dag.count(SharedLiterals(m)) == 15
assert dag.part(0, -5) == b"ababa"
assert histogram.counts(dag, m) == [5, 5, 5]
~~~

Each archive supports length, iteration, integer indexing and length(i) for the size of a record. For a tree or grammar, count(m) is the total across all records. The plural counts(m) gives one result **per record**. The histogram function returns one result **per pattern ID**. Duplicate dictionary entries count separately and overlap is allowed. The empty dictionary matches nothing. An empty dictionary word is rejected. Substring selection with an empty needle returns all record indices.

The optional SharedLiterals adapter keeps a bounded cache for a single matcher. It helps when the same long literal follows many different prefix states. Use a separate adapter per concurrent reader. On distinct pieces the extra lookup can cost more than it saves. The [matcher guide](matcher.md) covers the independent streaming API, fixed-width search and cache audit.

### Supply repetition counts directly

~~~python
import phrases
from matcher import Matcher

n = 10**12
blob = phrases.encode_runs([[(b"xy", n)]])
a = phrases.Archive(blob)
assert a.length(0) == 2*n
assert a.part(0, -5) == b"yxyxy"
assert a.count(Matcher([b"xyx"])) == n - 1
~~~

This example starts from a repetition count. It does not read or compress a two-terabyte input file. Retrieving an entire record still costs at least its output size. The grammar reader's default materialization limit is 64 MiB per requested range. Use part for small reads, or set max_materialize explicitly. The grammar count and histogram queries also accept max_entries to bound the number of cached product entries. An insufficient cache budget raises MemoryError.

## Correctness and measurements

* [Archive layouts and derivations](FORMATS.md) explain interval sharing, ordinal recovery, boundary-crossing matches, weighted automaton visits and resource limits.
* [Independent tests](tests/complexity.md) cover corruption with repaired checksums, deep trees, all byte values, terminal suffixes, overlapping patterns, partial reads and large symbolic examples.
* [Front coding](frontcode.md) describes the block formats and compares indexed reads against zlib with the row width known externally.
* [Matching](matcher.md) compares ordinary automata, native substring operations, fixed-width filters and repeated-literal reuse.

~~~sh
python3 -B bench.py --rows 256 --repeat 3 --memory --xz --histograms
python3 -B front_bench.py
python3 -B matcher_bench.py
python3 -B matcher_audit.py
~~~

The main benchmark also accepts --json for machine-readable results, --patterns to vary dictionary size, and --cases to select generated datasets. The window case is optional and deliberately puts equal incompressible blocks beyond the standard deflate window. The xz option needs Python's optional lzma module. Run the three specialized benchmark scripts with assertions enabled.

In the benchmark, common factors the longest prefix of the entire collection out of a scan. The memo_lines control caches exact pairs of line bytes and incoming matcher state. The entries ending in _unique search each distinct record and weight it by multiplicity. The vs_best column compares a query with the fastest of the six controls. The scans column gives the first integer number of queries whose savings exceed packing and opening costs, charging zero preparation to the control. A dash indicates no measured break-even or an inapplicable column. The synced measurement uses the same archive as shared and constructs a fresh SharedLiterals cache each time. The histogram measurements return a full per-pattern vector. Decode and read32 times include opening the blob. Read32 then fetches 32 reproducible random indices with replacement.

All formats use CRC32 to detect accidental damage. They are intended for local byte records with suitable memory and input limits. A checksum provides no proof of origin. Record order, multiplicities and bytes survive round trips. Filename metadata, timestamps and permissions are outside the formats.
