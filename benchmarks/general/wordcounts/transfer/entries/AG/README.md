# Ranking vocabulary from shared document edges

Use `rank = make(vocabulary, k)`, then call `rank(document)` on each complete
byte string. Vocabulary order assigns IDs starting at zero. Each reply is
a tuple of the first k IDs by decreasing frequency, with smaller IDs first
on ties. A stream retains its latest document, histogram, positive ranking,
last answer and an optional inverse vocabulary. All are local to that stream.

## Finding what to count

The first document gets a full regular expression scan and a Counter.
The first ranking walks the vocabulary without building a reverse map.
An identical document reuses the answer. If either version has fewer than
192 bytes, a changed document gets a fresh scan. Later calls build the
reverse map when applying edits or ranking a sparse histogram.

For larger versions the engine compares bytes at both ends, allowing a
different offset for each suffix. A 32-byte probe can reject an edge
immediately. Successively smaller blocks extend exact matches down to
eight-byte granularity. The suffix cannot overlap the prefix in either
version. The engine keeps a separator at the inner end of each retained
piece, shortening the matches as necessary. If a matched edge consists
entirely of one uninterrupted run, the entire edge returns to the scan.

The remaining old and new windows contain whole runs. No run can extend
across a retained separator. The engine uses a fresh scan if the windows
together exceed half the new document length. Otherwise it extracts runs
in both windows, cancels identical edge runs and applies the frequency
differences. This works for insertions, deletions and many edits together.
The size thresholds are heuristics. Shortening an exact match only adds
work inside the windows.

For example, the shared-text check repeats a 28-byte pattern twelve times.
Inserting a digit at the front leaves all 336 original bytes as a common
suffix. Keeping the first space with the suffix exposes `foo` and `0foo`.
Run extraction then covers three old and four new bytes. Detecting that
suffix still requires comparing the original 336 bytes, and the reverse
map can cost a vocabulary pass on this update.

## Maintaining the order

The histogram includes maximal ASCII letter, digit and underscore runs.
The vocabulary excludes digit-leading runs, so storing them intact cannot
award points to a substring. Other bytes are separators. Counts that drop
to zero leave the histogram.

For a power of two B at least the vocabulary size, each positive key is
`ID - B * count`. A larger count sorts before every smaller count, and
the low bits recover the ID. Small changes update keys in place when the
neighbors still bracket them. Other moves use binary search and list
removal or insertion. An absent key is treated as outside the visible
prefix. If every move preserves the first k positions, the old answer
remains valid. With fewer than k positive keys, inserting or deleting
one forces reconstruction. The first k vocabulary entries then supply
enough zero-count IDs to fill all remaining places. More than 32 distinct
keys in the edit histogram trigger a fresh ranking to bound list shifts.

## Limits and checks

Matching edges can reduce extraction and allocation for a local edit in
a long document. It still takes linear byte work in the worst case, with
temporary byte slices. Widely separated edits, very long runs and unrelated
versions can pay for discovery and a full scan. The small-document path
rebuilds the ranking on every changed snapshot. A fresh ranking can sort
all positive IDs, and each list move can shift that entire list. The
inverse map costs space proportional to vocabulary size once built.
Producing a fresh k-element tuple also costs work proportional to k.

Run `python3 -B check.py`. A scalar byte parser and independent full sort
check all returned IDs and retained replies. The streams cover extreme k,
interleaved vocabularies, short byte combinations, shifted seams, mixed
edits, batches and hostile alternation between unrelated documents.
These checks establish results for the tested inputs only.
