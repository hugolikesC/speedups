# Certifying that a final event sequence erases the starting state

A short sequence of events can force every possible starting state to the
same result, even when no individual event is a reset. This is a
synchronizing word of the finite automaton. Once proved, the result holds
for every history ending in that word. Examples include a bounded inventory
counter after many withdrawals and a controller whose final commands all
leave it in one operating mode.

The C11 entry point consumes the supplied transition rows, event arrays,
lengths and starting states. It returns one final byte per history in input
order. It requires valid state and event IDs, 1 to 256 states and event
types, at most 128 histories, at most 65,536 events per history and 262,144
in all. Input arrays can overlap. Output must be separate. No state survives
the call. Intermediate transitions must have no observable effects.

## Search and proof

For a history of length n, try suffix lengths 8, 32, 128, 512 and 2,048
up to n / 16. Short histories bypass the probes. Run the two extreme
states through a suffix until they agree or the suffix ends. Distinct
final states disprove constancy. Agreement at step j is conclusive for
two states. With more states the kernel uses the following checks.

1. Inspect the first j event maps in reverse order. A row whose adjacent
   entries are all equal is a reset. Otherwise test whether the row is
   nondecreasing or nonincreasing. Save each classification by event ID.
   If all j rows are monotone in either direction, their composition is
   monotone in one direction. Its extreme outputs bound every output.
   Equality proves the image is a singleton. A reset anywhere in that
   composition also proves this.
2. On encountering an unordered row, the kernel can try the middle
   starting state as another counterexample. When proof is still needed,
   start with the set of all states. For each event, map each live state
   once and emit each distinct destination once. A step number tags the
   destinations already emitted. The emitted prefix cannot grow past the
   number of inputs consumed, so compaction in place is safe. Induction
   gives exactly the image of the original set after each step. Stop
   early on a singleton and finish normally from its sole member.
3. A failed or unaffordable proof never authorizes skipping events. The
   next probe can try a longer suffix. A verified suffix is stored in a
   slot indexed by its last event. Reuse requires an exact byte comparison
   over the entire stored suffix. A previously verified reset as the very
   last event suffices on its own.

Without a certificate the history starts over at its supplied state.
Four independent histories advance together to the next completion.
Positions and states are saved by original index. Removing completed
lanes in descending order leaves every unprocessed lane intact. The last
one to three histories finish serially. Empty histories retain their
starts, and a one-state system always returns zero.

## Example

For four states let I be the identity, A be (0, 2, 0, 2) and B be
(1, 0, 1, 3), listing destinations in state order. A maps all states into
{0, 2}, and B maps both to 1. The suffix A B I I I I I I always ends at
1. Neither A nor B is constant.

One check uses 128 histories of length 2,048 with that suffix. For the
first, the endpoint probe applies four transitions, the exact image uses
four plus two, and the final walk uses six. The remaining 127 histories
use eight-byte suffix comparisons. These counts exclude classification,
initialization and bookkeeping. Replacing B by I in a fresh call restores
dependence on the starting state. The test verifies both calls.

## Costs and limits

The sum of attempted widths is at most n / 12 by geometric growth.
Endpoint walks, extra witness walks and the final walk together use at
most five transitions per unit of attempted width. Each history has an
additional n / 2 budget shared by ordered-row scans and exact image
transitions. An unresolved history adds n ordinary transitions. This
bounds transition work by less than 2n for positive n, excluding row
classification comparisons, cache checks and scratch initialization.

Testing adjacent bytes for equality costs up to S − 1 byte comparisons
per newly encountered equal-endpoint row. It happens at most once per
symbol and at most once per attempted width, since the row is then either
a reset or unordered. S is at most 256. The per-history suffix cache check
compares at most n / 16 bytes. With N total events, the overall worst-case
work is O(A + H + N) for the specified state bound.

The largest simultaneous local arrays contain 768 bytes, 512 unsigned
integers, 256 pointers and 256 step tags of type `uint_least16_t`. This
is 5,376 bytes on a machine with four-byte unsigned integers, eight-byte
pointers and two-byte tags, plus scalar locals and call overhead. The
maximum tag is 2,048. Pointers into the inputs are used only during the
call. No extra input padding is required.

Permutation tables preserve distinctions, so every probe on such a table
fails. A rare interior state can also survive after all sampled states
merge. The budget limits wasted work but can prevent finding a real
certificate. Resets outside the tested windows, different suffixes ending
in the same event and uneven lane lengths can all reduce reuse. Small
batches can favor a simple direct loop.

## Checks

Compile and link `kernel.c` and `check.c` as separate translation units
with a C11 compiler. The driver compares every output byte with serial
replay and checks the surrounding guard bytes. It exhausts all 729 pairs
of maps on three states over all four-event binary endings and all starts.
Other cases include a surviving interior state, partial proof exhaustion,
mixed monotone and unordered maps, overlapping input storage, empty and
maximum batches, the largest event and state IDs, varying lengths around
probe boundaries, repeated suffixes and a changed table on a fresh call.
