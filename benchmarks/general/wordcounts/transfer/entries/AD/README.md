# Skipping token counts when the top words have enough headroom

An editor or document viewer can have an entire new file and no edit
offsets. A short insertion may shift almost every token in the file.
The ranking can still be unchanged even if several counts have changed.

Call `rank = make(vocabulary, k)` once and then `rank(document)` for
each complete byte string in order. Vocabulary entries are distinct
ASCII identifiers. Their tuple positions are the IDs. Runs contain ASCII
letters, digits and underscores. A digit at the start disqualifies the
whole run. Every other byte separates runs. The answer is a tuple of
the first k IDs by decreasing count, breaking ties by increasing ID,
including zeros.

## Find two safe cuts

Keep the last document whose counts are known exactly. Check for
appends, prepends and their reversals first. Otherwise compare ranges
against a view of the shorter document, measuring prefix offsets from
the start and suffix offsets from the end. Both retained spans must
match byte for byte and cannot overlap. Bisection can stop with a few
extra bytes in the middle. A short replacement also gets a direct
suffix probe.

Widen the two middles together until no identifier run crosses either
cut in either document. A digit-led run needs the same protection as a
word. Removing the space in `9 foo` removes an occurrence of `foo`.
After widening, all counts outside the middles cancel. If the left
cut needs more than 64 bytes of retreat, overlap is poor, or the two
middles together exceed half the new file, count the new file afresh.

## Test the available headroom

For N words, encode a count c at ID i as the integer `i - N*c`.
Smaller keys rank first. For adjacent keys L and R, the largest
permitted loss in their count difference is exactly

    room = (R - L - 1) // N

Each count step closes the key gap by N. Keeping the gap strictly
positive handles both directions of an ID tie.

For a middle of B bytes, at most `(B + 1) // (length + 1)` occurrences
of a word fit, since consecutive words need a separator. Bound each
winner's possible loss using its length, the old middle size and its
current count. If the next word has length W, the largest new middle
size allowed by these bounds is

    bound = (room - loss + 1) * (W + 1) - 2

Test adjacent winners and, when k is smaller than N, the last winner
against the best excluded key. At that boundary use the shortest word
length in the entire vocabulary. A lower-ranked, shorter competitor may
gain more copies per byte. Every excluded key starts at least as far
behind. Once the winner on the left has count zero the remaining tail
is all zeros, so requiring that no word fits suffices.

Stop at the first failed bound. If all pass, their minimum also covers
any future pair of middles with at most this removal size and at most
that many added bytes. Reuse the saved tuple without tokenizing the
middles. Keep comparing against the **counted** document so successive
small edits cannot spend the same margin twice. The headroom is exact.
The byte bounds are sufficient and can reject harmless edits.

## When counting is necessary

Use a byte regular expression and a counter on each middle. Subtract
the old frequencies, update the affected keys and repair their positions
by binary search. A key still between its neighbors stays in place.
Only a displaced span of winners needs its IDs decoded again. An
unchanged order reuses the original tuple. Large batches rebuild the
sorted list to avoid repeated list shifts.

The index stores all positive counts plus any missing zero-count IDs
from 0 through k that exist. This covers the top k and the next key,
since every omitted zero already has at least k+1 earlier IDs. A full
recount builds the same index. Previously returned tuples never change.

## Example and costs

Use the vocabulary `(b"blue", b"red", b"green", b"ink")` and k of 3.
Start with 128, 100, 72 and 2 copies respectively, each followed by
one space, for 1,480 bytes. Append `b"red "` once per snapshot. The
first two words can give up 28 count steps because blue wins a tie.
The smallest insertion bound is 114 bytes. The first 28 appended
versions total 43,064 bytes of input. A full extraction on each would
tokenize all of those bytes. Here the initial count and prefix checks
suffice for those versions. The 29th append reaches 116 bytes and red
takes first place. Comparing those common prefixes still reads data.

Vocabulary setup visits all N words. Matching ends can take linear
work in file length. Testing a fresh bound visits at most k pairs.
For A stored keys a move may shift O(A) list entries and a changed
answer can copy O(k) IDs. Rebuilding sorts up to A keys. Full counting
also allocates matches and counts for words outside the vocabulary.
Persistent state holds the vocabulary index, live keys, one reply and
at most two documents. Scattered edits, frequent ties, long runs and
large shifts through the ranking can erase the savings. No elapsed
time comparison is inferred.

## Checks

Run `python3 -B check.py`. An independent byte scanner and full sort
check 2,893 replies from 893 snapshots and revisit the saved replies.
Cases include interleaved cutoffs, repeated documents, short arbitrary
bytes, shifted edits, shorter challengers, a 4,097-byte identifier,
separator changes, disjoint versions and batches that replace many
ranked words at once.
