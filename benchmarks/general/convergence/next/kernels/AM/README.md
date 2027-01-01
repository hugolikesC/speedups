# Compose short event sequences before walking the state chain

Many independent histories can use the same finite transition table. A
machine monitor might receive open and close signals. A document reader
might distinguish text, separators and quotes. When only the terminal
state matters, one lookup can apply a whole fixed-length sequence of
events. The implementation decides how many events to combine from the
alphabet size, state count and amount of unresolved work in this call.

## Example

Take three states and two event rows. Event 0 maps the states to
`[1, 2, 0]` and event 1 maps them to `[0, 2, 1]`. The compiled row for
`01` is `[2, 1, 0]`. In particular, state 0 goes to 1 and then to 2.
With 66 events the four pair rows occupy 16 bytes at a stride of four.
The fourth byte in each row is padding and is never read. Starting in
state 0 and applying `01` 33 times ends in state 2.

## Deciding what needs a forward pass

An empty batch produces no writes. One state always gives zero, and
histories shorter than eight events use the original recurrence directly.
For an alphabet with multiple symbols, histories of at least 24 events
can first eliminate their entire prefix.

* Check the last four rows for a reset. Equal samples merely permit a
  full comparison of adjacent entries. Equality of every adjacent pair
  proves all inputs lead to the same state. Only the events after the
  reset remain.
* Try suffixes of 4, 16, 64 and 256 events as the budget permits. Run
  states zero and S minus one together, saving the path from zero. Two
  different terminal states disprove convergence. If they agree, start
  each remaining state at the same cut. Stop its walk as soon as it
  meets the saved path at the same step. Determinism makes the rest
  identical. Only after every state is covered is the answer final.

The trial walks share a budget of one sixth of the history length.
Exhaustion or inconclusive evidence leaves the original input and
starting state intact. No assumption about reachable states is needed.

## Word construction and execution

Let B be the sum of unresolved lengths and P the smallest power of two
at least S. For each pair of equal-length words u and v, the combined
row at state x is `row_v[row_u[x]]`. This is exactly the result of u
followed by v. By induction from single events all compiled rows return
a valid state and agree with sequential execution. The row number is
the base-A value of the word, with its first event most significant.

The kernel considers pairs, then four-event words, then eight-event
words for alphabets of at most two symbols. Each complete level must
fit in B/4 bytes including padding. Failure to fit leaves the previous
width in use, possibly one. For unary histories with B at least 16S,
squaring the single row 16 times gives all powers needed for lengths
through 65,536. Applying powers for the set bits of each length composes
exactly that many copies of the same transition.

For binary words of eight events, place event i at bit 8i of an unsigned
64-bit value. The multiplier has set bits at 9j for j from 0 through 7.
All sums 8i + 9j are distinct in that range, so there are no carries.
The terms with j equal to 7 minus i land at bits 63 minus i. Other terms
lie below bit 56 or drop out under unsigned multiplication. The high byte
therefore supplies the word number. Explicit byte reads remove any
dependence on alignment or host byte order.

A short leading remainder leaves a whole number of words per history.
Four independent chains advance by their shortest remaining length.
The word width is fixed for a strip, with no decisions on event values.
Finished histories write to their original output indices. Removing them
in descending lane order lets pending histories fill the gaps without
processing any event twice in the forward pass. Fewer than four remaining
chains finish individually. No load needs a sentinel or padding in an
input. All input buffers are read-only and may overlap.

## Work and storage

For N events, H histories and S states, the reset tests compare at most
4HS bytes. Suffix trials use at most N/6 transitions. With at least two
symbols each compiled level is at least four times as large as its
predecessor, so their combined allocation is at most B/3 bytes. With a
single symbol three small levels use at most 3B/4 bytes, or the separate
power path constructs 16S entries and checks 17 bits per history.
Ordinary forward execution consumes all B event bytes. At width w it
performs at most B/w word lookups plus fewer than w leading transitions
per history. Setup, address arithmetic and output writes are additional
work. The bounds give linear work in N plus O(HS + H).

The last level uses at most 65,536 bytes. Its predecessor uses at most
4,096 because its row count is the square root of the final count and
P is at most 256. A third level occurs only for binary or unary words,
where the earliest level needs at most 1,024 bytes. The fixed pool thus
uses 70,656 bytes and also serves the unary path. Other main arrays are
128 job records, 256 row pointers and a 256-byte witness path. With
eight-byte pointers and 24-byte records these arrays and the pool total
76,032 bytes, counting both helpers. Scratch is local to the call.

A large alphabet can rule out every compiled level. Reversible maps
waste convergence probes. Short or uneven batches can leave little
independent work, and a larger compiled table can displace useful cache
contents. Padding near a power-of-two boundary can also prevent a wider
level from fitting. No speed comparison follows from lookup counts alone.

## Checks

Link `check.c` and `kernel.c` as separate C11 translation units. The
checker compares every result with a serial walk and checks output
guards. It covers empty histories, aliased inputs, all two-state binary
maps, every binary eight-event code, uneven lengths, complete and false
convergence, resets, unary powers and the maximum aggregate event count.
