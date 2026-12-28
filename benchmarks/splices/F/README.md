# Reference answers for byte splices

Run `python3 -B -bb check.py` with Python 3.10 or newer. The checks use synthetic data and a separate replay based on mutable byte slices.

`validate((initial, scan, merge, edits))` returns a list. Entry zero is the initial answer. Entry `i + 1` is a full scan after edit `i`, including when the edit leaves the document unchanged. All answers come directly from `scan`.

The sample and edit triples must be plain tuples. The validator checks all 48–128 edits in the plain list before calling either callback. Plain integer offsets refer to the current document and must satisfy `0 <= start <= stop <= length`. Initial content and inserted chunks must be plain bytes. Each chunk and document may occupy at most 512 KiB. The lengths of all versions together must total 1,000,000–20,000,000 bytes inclusive. The stream needs a nonempty insertion, a deletion and a replacement with both sides nonempty.

## Summaries and laws

`summary_bytes(value)` validates the tree, then returns `ascii(value).encode("ascii")`. These literals distinguish nested booleans from integers and retain byte escapes and tuple structure. The allowed exact types are integers with magnitude below 2¹²⁸, booleans, `None`, bytes of length at most 128 and tuples with at most four tuple layers. Each scalar or empty tuple counts as one of at most 64 leaves, including repeated occurrences.

The validator repeats each complete scan and every merge. It checks both empty identities and tests ordered splits across versions, including selected edit boundaries. For three pieces it checks both adjacent pairs against direct scans before checking both groupings. A final merge can otherwise conceal a bad intermediate answer. Seven extra probes include all 256 byte values and a split between CR and LF.

## Cost and limits

For summed length `S`, scans receive at most `4*S + 8192` bytes. Two scans cover the whole version, the pieces cover it once, and the two adjacent pairs overlap by at most 32 bytes. This bound includes the probes. Storage covers the returned answers, the current document and a constant number of temporary copies and summaries.

Finite checks can expose violations but cannot prove the laws or callback purity. The validator receives a single sample and treats both callbacks as opaque. Case labels, variation across seeds, realism and the 1–2 MiB limit for Python byte loops or frequent callbacks require separate review.
