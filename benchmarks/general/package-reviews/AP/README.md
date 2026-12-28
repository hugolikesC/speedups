# Word ranking under repeated text and sparse counts

The public ranker and the experimental path matched an independent full
recount on 1,477 revisions in 12 streams. Two avoidable costs surfaced.
Repeated text can send the gap finder to a distant copy of an unchanged
phrase. A short replacement can also cause a scan of a large vocabulary
even when almost every frequency is zero.

## Reproduction

Run this command from the directory containing this audit in the current
checkout layout.

```sh
python3 -B audit.py ../../../..
```

The sole argument is the repository root containing the Python package.
Use Python 3.10 or later. The test imports the package from that root and
needs no installation. Its diagnostic checks and experiment use private
helpers from the reviewed revision.

The oracle extracts maximal runs of ASCII letters, underscores and digits
with a byte regex. It drops complete runs that start with a digit. It
recounts each document and sorts all IDs by decreasing count, preserving
ascending ID order for ties. The checks compare the entire ordered tuple,
exact types, every frequency and all saved replies after clearing state.

The inputs include empty documents, repeated equal snapshots, byte-sorted
vocabularies from the first document, clearing and reseeding counts, and
three seeds with too few distinct valid terms. For each cutoff, 392 revisions
combine seven possible left fragments, seven right fragments and eight
boundary strings at two distant positions. Another stream splits and
rejoins a 4,800-byte word. Dense ties rotate winners across the ID boundary.

## Try the aligned copy first

Each of 24 documents has two changing three-letter labels surrounding
1,024 copies of `ink pad `. The input is 8,200 bytes per revision. The
ordinary gap search takes the first matching 192-byte window, which can
lie far from its old position. The resulting gaps led to 24 full recounts.

The experiment retries an otherwise rejected plan for equal-length
documents. It verifies the middle window at its original offset, finds a
separator inside it and applies the existing gap search on either side.
The cut follows the same non-word byte in both versions. No complete token
can cross it, so subtracting and adding the remaining whole-token regions
preserves the counts. A matching window alone is insufficient if it falls
inside a long word. The trial falls back in that case.

The first document still needs 8,200 bytes of tokenization. Each of the
23 later comparisons left 90 bytes to tokenize across both versions,
including separator bytes inserted when joining gaps. This gives 10,270
bytes in place of 196,800. Discovery still compares bytes and the retry
adds another search. A production variant could test the aligned position
before searching for the first occurrence. A shifted copy or unrelated
rewrite can make that probe unproductive.

## Keep only positive scores when the vocabulary is sparse

The short stream contains 96 distinct 48-byte documents with four active
terms each, plus an unknown term and a digit-led run. The vocabulary
contains 8,192 names and the result needs eight IDs. The short-document
fallback projects the entire vocabulary through the count table at every
reset. That gives 786,432 count lookups.

The trial instead looks up each distinct run in the vocabulary on reset.
It stores only positive scores, applies subsequent count deltas and sorts
positive IDs by decreasing count then increasing ID. When only m positive
IDs exist and m is less than k, at least k minus m of the first k IDs must
have zero count. Scanning those IDs in order supplies every required tie
without allocating a dense zero vector.

The trial did 576 vocabulary lookups on resets, generated 384 positive
sort keys and made 384 zero-membership checks. Both paths tokenize 4,608
bytes and require a vocabulary dictionary built once per stream. These
figures count different operations and exclude the one-time dictionary
construction, validation, output and cleanup.

The sparse alternative can lose when many terms are active. In each
44-revision dense stream, the public logic needed only three full resets
and both paths tokenized 11,260 bytes. The trial produced 22,059 positive
sort keys. The existing maintained ranking can avoid most of this sorting
after small edits. A practical implementation should retain that option
for dense scores and account for the cost of changing representations.

## Interpretation

Counts for the public path are projected by replaying its plan and
accounting for each reset and gap. They exclude discovery comparisons,
hashing costs and work inside the ranking index. The trial reuses the
package tokenizer and delta routines, while the oracle is independent.
The trial handles validated inputs and does not implement the public
error recovery contract. These tests provide no elapsed-time estimates.
