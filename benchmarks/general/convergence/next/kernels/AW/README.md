# Shortening state dependencies with composed transition tables

A finite-state history can describe a parser, an editor mode or the status
of an item moving through a workflow. When the caller needs only the final
state, a sequence of events can be represented by a single function from
states to states. This kernel builds such functions for small words when
the current batch contains enough complete words to justify considering
the extra work. All tables are local to the call.

## Composition and indexing

Let T(a) be the transition for event a. Pair row aA + b at state x
contains T(b)(T(a)(x)). Applying one row therefore reproduces the two
steps in their original order. Composing two pair rows by the same rule
gives the row for a four-event word. Its index is the base-A number with
the first event as the most significant digit.

For example, take the two transition rows (1, 2, 0) and (2, 1, 0).
The word 0, 1, 1, 0 takes state 1 through 2, 0, 2 and finally 0. In a
batch using four-event rows the same word indexes row 6, which is
(2, 0, 1). Entry 1 gives 0.

When A is at most four, one multiplication computes the four-event
index. Put the events in increasing byte positions of an integer and
multiply by a value whose bytes in that order are 1, A, A² and A³.
The first four product bytes contain successive base-A prefix values.
For prefix length j the maximum is A to the power j minus one, at most
255, so no carry can contaminate the next byte. The high byte of the
low 32 bits is the desired index. Explicit shifts define byte order
and use only the four valid event bytes. Other alphabets use ordinary
radix arithmetic.

## Paying for setup

Histories shorter than four events run directly. A one-state machine
always returns zero. For other non-unary histories of length n at least
both 64 and S, the kernel first checks for a constant final transition.
It can also certify a longer suffix. Let d be the lesser of 6S and
floor(n / (3S)). If d is at least two, run states 0 and S−1 forward over
that suffix until they meet or finish. Different final values rule out
a constant suffix of this length or shorter. Meeting only authorizes
verification.

Verification starts with the final row F. Prepending an event a replaces
each entry x by F(T(a)(x)). Induction gives the exact suffix function
for every possible entering state. Equality of all adjacent entries
certifies that the prefix cannot affect the final state. Failed probes
leave the entire history for ordinary processing.

Let W be the remaining event count and B(k) the sum of floor(n / k)
over remaining histories. For an alphabet of one event, if W is at least
17S, repeated squaring builds the 17 powers needed through length 65,536.
Each length selects powers by its set bits. Their exponents sum to the
required length. Otherwise the ordinary block selection applies.

* Pair rows need P = S A² bytes. Build them only if 2P ≤ B(2).
* Four-event rows need Q = S A⁴ additional bytes. Build those only if
  2Q ≤ B(4). The code tests this by division before forming the product.
* If neither table qualifies, use the original transition rows.

Up to four independent histories advance together through a common
multiple of the selected block length. Each retains its original result
index. Complete groups use the composed rows and any final fragment
uses individual events. At least one history finishes per round. Survivors
compact towards lower indices, so no unprocessed entry is overwritten.
Only the result array receives output. Input buffers can overlap.

## Bounds and limits

For N total events the work is O(N + H). A suffix proof constructs at
most d−1 extra rows, each costing O(S), and dS ≤ n / 3. The initial
constant check costs at most O(n). Pair setup uses P ≤ W / 4 entries.
With four-event rows P ≤ Q ≤ W / 8, so their combined size also fits
in 65,536 bytes. Unary setup fits in 4,352 bytes. The same local array
holds any of these plans. Other large locals are 128 history descriptors
and two 256-byte suffix rows. With 24-byte descriptors these arrays
total 69,120 bytes even counting the scratch rows alongside the main
table, below the 96 KiB stack budget with room for scalar locals.

For a surviving history of length n the forward state dependency chain
has floor(n / k) grouped lookups and n modulo k individual lookups.
This count excludes probes, table construction, indexing and scheduling.
Large alphabets can preclude grouping. A concentrated stream can pay for
many unused words. The suffix test can miss an earlier reset, or two
probe states may meet even though other states stay distinct. In the
latter case verification costs work without eliminating the history.
Independent histories may already expose enough parallelism to make
the decoding and larger working set unattractive.

## Differential checks

Link `check.c` with `kernel.c` as separate C11 translation units. The
checker compares each result with a direct loop and checks the surrounding
output bytes. It includes every pair of maps on three states for all
binary histories through length four and all starts. It separately
exercises every four-event word for alphabet sizes two through five,
synchronized and unsynchronized suffixes, shared input storage, setup
boundaries, uneven lane lengths, empty batches and maximum-size inputs.
