# Rank words as a document changes

Use `speedups.words.WordRanking` when a caller sends a complete byte document after each edit and you want the most frequent names from a fixed vocabulary. No edit offsets are needed. Insertions, deletions, repeated text, empty input and unrelated replacements are valid.

~~~python
from speedups.words import WordRanking

ranking = WordRanking((b"apple", b"pear", b"plum"), k=2)
first = ranking.apply(b"pear pear plum 2apple")
assert first == (1, 2)
assert tuple(ranking.vocabulary[i] for i in first) == (b"pear", b"plum")

assert ranking.apply(b"apple pear plum") == (0, 1)
assert ranking.apply(b"") == (0, 1)
assert first == (1, 2)  # Earlier answers remain valid.
~~~

The vocabulary's tuple positions are the zero-based word IDs. Each result is a tuple of exactly `k` IDs, ordered by decreasing frequency. Smaller IDs win ties, including ties between absent names. The result contains IDs only.

## Derive the vocabulary once

If the first document defines the names you care about, use `from_first` to collect those names and seed their counts in one tokenization pass. The IDs follow ascending byte order. Read the first ranking with `apply(raw)`.

~~~python
raw = b"red green blue green 42red"
ranking = WordRanking.from_first(raw, k=2)
assert ranking.vocabulary == (b"blue", b"green", b"red")
assert ranking.apply(raw) == (1, 0)
assert ranking.apply(b"gold gold red") == (2, 0)

ranking.clear()
assert ranking.apply(b"gold gold") == (0, 1)
~~~

`gold` never entered the vocabulary. `clear()` releases the saved document and its count and ranking state. It preserves the vocabulary and `k`. Make a new instance to change either. Use a separate instance per stream and one caller at a time. Calls cannot overlap. The reentry guard does not provide thread synchronization.

## Exact byte rules

A token is a maximal run of ASCII letters, digits and underscores. The entire run is ignored if it starts with a digit. For example, `b"9red"` contributes nothing, `b"red9"` is one name and `b"red_blue"` is one name. Upper and lower case are distinct. All other bytes are separators, including NUL and each byte above 127. For example, `b"red\xffblue"` contains two words. This is byte classification with no Unicode decoding, case folding or language-specific parsing.

* `WordRanking(vocabulary, k)` accepts a nonempty plain tuple of distinct plain bytes names. Each name must match `[A-Za-z_][A-Za-z_0-9]*` in full. `k` is a plain integer from 1 through the vocabulary size.
* `WordRanking.from_first(raw, k)` requires a plain bytes document containing at least `k` distinct valid names. `apply(document)` accepts any plain bytes document, including `b""`.
* `vocabulary` is a read-only tuple. Every answer is an immutable tuple of plain integers and stays valid after further edits or clearing.
* Invalid types, including subclasses, bytearrays and booleans in place of integers, raise `TypeError`. An invalid name, duplicate name, out-of-range `k` or insufficient initial vocabulary raises `ValueError`. Rejected document types leave the saved state intact. An interrupted in-place update can discard the cache, so the next successful call can safely recount. Saved answers are unaffected.

## Why partial counting works

The implementation compares equal bytes at both ends, even if their offsets shifted. It moves each boundary to a document endpoint or just after a separator on both sides. This matters when a single added character joins two words. A matching window inside a large changed region can provide another shared separator. A repeated window may align with a distant occurrence. Every skipped region still has identical bytes between safe boundaries, so it contributes exactly the same whole tokens.

At most four pairs of regions remain. Count the removed and inserted bytes separately, placing a space between disjoint regions. Apply net frequency changes to [TopK](ranking.md). An identical snapshot reuses the previous answer. Short inputs and large changes trigger a complete recount. The saved state retains a single document, the fixed vocabulary, its lookup and ranking information. Full recounts can also allocate temporary tokens for the entire input.

Comparing documents can still require linear work in their byte lengths. Full ranking may sort all vocabulary IDs. Local edits in a large document can avoid most tokenization and ranking, while tiny documents, many scattered edits, very long tokens and frequent wholesale rewrites can favor a full scan. Measure on your own stream, including construction and the first document.

## Relation to the experiment

This class adapts the [word-count experiment](../benchmarks/general/wordcounts/README.md). That experiment's implementation uses a callable and separate factories. The package exposes `apply`, `clear`, a read-only vocabulary and a class constructor for first-document seeding. It also guards overlapping calls and detaches mutable state before updating scores. The earlier experiment measured its own implementation. Its times do not measure this class. A fair comparison must charge vocabulary creation on both sides when starting from a first document.
