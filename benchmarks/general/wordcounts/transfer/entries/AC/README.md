# Reusing word counts across shifted paragraphs

Call `make(vocabulary, k)` once per stream and pass each complete bytes
snapshot to the returned function. Vocabulary entries are distinct
case-sensitive ASCII identifiers. The result is a tuple of the first
k vocabulary positions by decreasing count, breaking ties by increasing
position. Zero counts participate. Each call updates just this stream.

## Find the text that needs counting

Keep the previous snapshot and its aggregate positive counts. Equal
snapshots can return the last immutable answer immediately. Otherwise,
compare prefixes and suffixes directly against views of the old bytes.
Each successful comparison extends a proven common region. A failed
comparison reduces the search range. Stopping with some common bytes
still in the middle only adds work.

A shared prefix may end inside an identifier, so shorten it through a
separator. Likewise, leave a separator at the start of the shared suffix.
If a separator cannot be found on one side, include that entire side
in the middle. The two retained ends never overlap. This handles edits
that split a token, fuse two tokens or turn a digit-led run into a word,
even when the token is longer than the search windows.

For a large middle, split both sides at blank lines. These variable-size
groups follow the text through insertions, deletions and moves. Count
each distinct group on both sides and subtract its old multiplicity
from its new one. An unchanged group's token summary already contributes
the correct amount to the stored total. Its bytes can be dropped without
materializing a separate token table. Dictionary matches require exact
byte equality even in the presence of hash collisions.

Join residual groups of equal signed multiplicity with a newline.
For large residuals with weight +1 or −1, repeat cancellation at individual
line boundaries. All these cuts and joins occur at nonword separators,
so the token counts add independently. Tokenize each remaining batch
once, multiply its counts by its signed weight and apply the net changes.
For example, a paragraph moving from two copies to five contributes three
times one scan of that paragraph. The bytes regular expression `\w+`
extracts maximal ASCII word runs. A digit-led run cannot be in the supplied
vocabulary, so lookup rejects it in full. Non-ASCII bytes separate runs.

A new stream, a snapshot below 512 bytes or a shrink by more than half
uses full extraction. So does a patch whose remaining text is at least as
long as the new snapshot. The 4096-byte grouping threshold and common-end
search cutoffs are heuristics. They affect the amount of work only.

## Keep enough leading scores

Pack each positive score as `id - (count << bits)` with enough low bits
for every ID. Python integers preserve the full count. Smaller scores
rank first and masking recovers the ID. Maintain all scores strictly
below a ceiling, initially zero. A large sorted set can be trimmed to
k plus the larger of k and 32 spare entries. The first excluded score
becomes the new ceiling. Each changed count retires its old score and
inserts its new one whenever the corresponding score is below the ceiling.

If no such entry changes, the previous answer still holds. If fewer than
k remain under a negative ceiling, rebuild from all positive counts.
At ceiling zero all positive counts are present. To fill missing places,
enumerate unused IDs in ascending order. The first k IDs must provide
enough zeros because at most the total number of positives can occur
among them.

## Work and limitations

In the first paragraph rotation in `check.py`, 128 distinct groups of
two to ten lines move by 37 positions. The new snapshot has 761 lines
of content with two identifier runs each. Full extraction would tokenize
1,522 runs. The equal multisets leave no text to tokenize on this update.
Splitting, hashing, equality checks, allocation and release still cost
work. This example establishes no elapsed-time result.

The retained state consists of the vocabulary index, one document,
positive counts, the leading scores and one answer. Temporary splits
and token lists can take space proportional to both documents. A local
edit can still require comparing all shared bytes. Rewriting every line
can pay for cancellation and then a full count. Long unbroken runs may
force the entire text into the patch. Large k makes sorting and copying
the leaders expensive, and exhausting the spare entries can force a
sort of every positive score.

Run `python3 -B check.py` for a byte-by-byte oracle, interleaved streams,
saved answers, arbitrary bytes, long runs, shifted and duplicated groups,
sparse edits and hostile rewrites. The checks use valid immutable inputs
and one sequential caller per stream.
