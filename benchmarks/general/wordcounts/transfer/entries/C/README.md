# Vocabulary ranks from matching file fragments

Call `make(vocabulary, k)` once, then give the returned function a complete byte string on each request. IDs are positions in the vocabulary. Each reply is an immutable tuple ordered by decreasing frequency and then increasing ID.

## Finding reusable text

A repeated document can reuse its reply immediately. For larger revisions the evaluator looks for a marker that begins with a separator. It samples up to 8,192 bytes and prefers a separator occurring roughly once per 512 bytes. If spaces or other separators occur too often, it can extend one with following bytes. Fragments can have different lengths, and insertions can shift their locations.

Splitting at a marker produces a head and a sequence of suffixes. Each suffix represents the **whole marker followed by that suffix**. For example, splitting `red apple red apricot` at ` ap` gives head `red` and fragments ` apple red` and ` apricot`. Restoring the letters in the marker is essential.

Each fragment begins with a separator, so a word cannot cross a cut. Frequencies add even when fragments move. The evaluator cancels identical fragments by exact byte equality and multiplicity. It handles the head separately. Joining unmatched fragments with their markers restored preserves every word boundary. The count change is the added text's tally minus the removed text's tally.

## Full extraction and ranking

Small or unrelated documents use a full scan. When starting an index, two substring probes can reject a candidate for reuse. Probe matches alone never authorize a count change. Too many cuts or a combined patch larger than half the new file also cause a full scan.

Both paths translate every nonword byte to a space and split the result. Digits stay in the runs. A run such as `9foo` cannot match a legal vocabulary entry, so it contributes nothing, including no occurrence of `foo`.

For a power of two B at least as large as the vocabulary, sorting ID minus B times frequency gives the requested order. Positive counts have negative keys. Up to 16 changed IDs are removed and reinserted by binary search. Larger changes rebuild the order. Zero-count IDs fill any remaining places in ascending order. Python integers keep the counts exact.

## Limits and checks

Splitting and comparing can still read the whole file. The method also holds the previous file, one fragment inventory, the vocabulary and its ranking. Repetitive markers, scattered edits, long identifiers and changes of format can leave little reusable text. Sorted list edits may move many references. A failed reuse attempt adds work before full extraction.

Run `python3 -B check.py` with Python 3.10 or later. A separate regular expression and full stable sort check every answer, including saved replies, shifted and reordered text, merged words, non-ASCII separators, counts above 65,535 and complete rewrites.
