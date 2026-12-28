# Rank words across complete snapshots

A document editor can send complete byte strings without saying where it
edited the file. This experiment updates exact word frequencies and
ordered top IDs from those bytes alone. It uses only Python 3.10+ and
the repository's [TopK](../../../docs/ranking.md) implementation.

## Try a stream

Run this from the repository root.

```python
from benchmarks.general.wordcounts.incremental import make

vocabulary = (b"apple", b"pear", b"plum")
top = make(vocabulary, 2)
assert top(b"pear pear plum 2apple") == (1, 2)
assert top(b"apple pear plum") == (0, 1)
assert top(b"") == (0, 1)
```

Pass a nonempty plain tuple of distinct plain bytes matching
`[A-Za-z_][A-Za-z_0-9]*` in full. Position defines the zero-based ID.
Use a plain integer `k` from 1 through the tuple length. The returned
callable processes one complete plain bytes object at a time, including
empty input. Its result is a plain tuple of `k` plain integer IDs in
decreasing count order. Smaller IDs win ties, including zero counts.
A reply remains valid after later calls. Create a new callable for each
independent stream and use one caller at a time.

Words are maximal ASCII letter, digit and underscore runs. A digit in
first position invalidates the **entire** run. For example, `9foo`
contributes no `foo`. All other bytes, including every high-bit byte,
are separators. Match case exactly. No decoding, language parsing or
normalization occurs.

`incremental.from_first(raw, k)` instead derives the sorted vocabulary
from the first snapshot and returns `(vocabulary, top)` with its counts
already loaded. Call `top(raw)` to get that first reply. The snapshot
must include at least `k` distinct valid words. A name that appears only
in a later snapshot never gets an ID.

## Why the counts remain exact

1. Compare expanding or shrinking documents at both ends in descending
   powers of two, stopping after 32-byte probes. Only exact matching
   blocks leave the working region. The two ends cannot overlap.
2. Restore enough matching bytes to make every cut a document endpoint
   or a position immediately following a separator in both documents.
   Within a large unmatched middle, a shared 192-byte window can supply
   another such separator. Partition at the same separator in both
   copies and repeat on either side, at most two levels deep. A repeated
   window can waste work by aligning distant copies. It cannot alter
   the answer.
3. The remaining old and new regions contain whole tokens. Between them,
   every skipped run is identical on the two sides and no token crosses
   a cut. Subtract counts in the old regions and add counts in the new
   regions. Insert separators when counting multiple regions together.
   Only named IDs with a nonzero net change need a score replacement.
4. Full counting handles initialization, short snapshots and patches
   whose combined old and new region lengths exceed half the new
   document. Exact repeated snapshots reuse the prior answer.

The search can still compare or scan most of both documents. A bounded
number of probes per size and a fixed partition depth limit this search
to linear byte work. At most four region pairs remain. Counting uses
built-in byte operations and expected constant-time hash lookups after
hashing each word. A fresh rank can sort all `n` IDs in
`O(n log(n+1))`. The retained state consists of one document, the
vocabulary, its index, the scores and the ranking. Temporary storage
can include tokens for the entire new document. Frequent rewrites,
large boundary-spanning tokens and tiny inputs can make a full scan
preferable.

## Comparisons

The [plan](PLAN.md) repeats one known history and charges discovery of
the first vocabulary. Direct, Builtin and Package reuse the
[original full-input methods](../histories/histories.py). Split uses
classification, splitting, counting and sorting on each changed
document. Incremental uses the method above. Complete stream duration
includes setup, ranking, reply construction and release.

For separate transfer tests `incremental.make`, `controls.direct`,
`controls.package` and `controls.split` all accept `(vocabulary, k)` and
return a callable for complete snapshots. The controls trust valid inputs.
Direct uses regex matching and stable sorting. Package matches by regex,
discovers score changes and runs checked TopK. Split uses byte translation
and stable sorting. Direct and Split can skip equal successive documents.
The controls never receive future input. A reusable input sample is
`(vocabulary, k, documents)` with a tuple of complete byte strings. This
boundary has a supplied vocabulary, so keep those results separate.

## Reproduce

Run in `benchmarks/general/wordcounts/`. The offline checks need no
network, Git history, credentials or third-party packages. Tests create
temporary files with synthetic clock values. Each recorded comparison
contains the full order, warmup, ten measured passes and checksums.

```sh
python3 -I -B -S -bb check.py
python3 -B trial.py --check
python3 -B trial.py --verify py313.json py315.json
python3 -B trial.py --replay py313.json py315.json
python3 -B tables.py
```

`--verify` checks the source and data pins, regenerates the independent
reference and work counts, and validates recording structure. It cannot
authenticate measurements. `--replay` also compares every method with
the oracle once without reading a clock. The tests cover all single-byte
separator choices, large runs, shifts, insertions, deletions, reversions,
ties and unrelated simultaneous edits. They check region boundaries,
every score and retained ordered replies.

Only the initial freeze uses `python3 -B trial.py --freeze` to create
`sources.json`. Keep that file unchanged when reproducing the comparison.
Use separate empty output paths and run one interpreter at a time.

```sh
PYTHONHASHSEED=280173 python3.13 -B trial.py --measure --out local313.json
PYTHONHASHSEED=280173 python3.15 -B trial.py --measure --out local315.json
python3 -B trial.py --replay local313.json local315.json
python3 -B tables.py local313.json local315.json --out LOCAL.md
```
