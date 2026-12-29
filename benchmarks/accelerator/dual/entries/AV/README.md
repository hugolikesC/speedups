# Reusing results when repetition starts late

Suppose a shop packs ten units per carton and charges two credits per
order plus three per carton. Preparing the quantities 1, 10, 11, 20 and
21 gives carton counts 1, 1, 2, 2 and 3. The charges in order are 5, 5,
8, 8 and 11. Even distinct orders can share the second calculation.

## Choosing when to index

For fewer than 48 inputs the mapper calls the two functions directly.
Longer batches start with a group of 16 positions. Two dictionaries
associate inputs and prepared values with positions in the output. A
known input saves both calls. Otherwise the mapper prepares the input
and checks whether a previous position already has the answer for that
intermediate value. A new answer is completed before the next input.

If at least one position in eight reuses an answer, the next group
doubles in size up to 128 positions. When few hits come from inputs,
the mapper stops indexing them and keeps checking prepared values.

When reuse is rare, nested maps process the next 32 positions directly.
Continued misses double this gap up to 256 positions. Each gap ends with
another group of 16 checking both stages, if enough inputs remain. The
dictionaries survive the gap, so even a cycle longer than one group can
produce hits across groups. The mapper never extrapolates a pattern to
unseen positions.

## Correctness and limits

Each dictionary holds only one exact type at a time. Switching between
plain integers, strings and bytes starts a fresh dictionary for that
stage. Other values bypass its lookup. This avoids comparing bytes with
text or invoking a custom equality or hash method. An earlier position
always refers to a completed result, including None, False or an
unhashable object. Results are never used as keys.

Each stage reserves room for a whole group by clearing its dictionary
if the group might exceed 4096 keys. Output storage is linear in the
batch length. The thresholds are heuristics. Short runs between groups
can escape detection, alternating types can repeatedly discard useful
entries, and very cheap functions may cost less than indexing.

No callback error is interpreted as a missing key. In a direct stretch,
either callback raising StopIteration shortens the nested map. A length
check converts this to RuntimeError. Indexed groups convert that exception
explicitly. Other errors propagate immediately.

Run `python3 -B -S -bb check.py` to exercise both paths and their transitions.
