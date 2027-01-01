# Composing finite-state transitions in a bounded flat table

A state machine can describe a display mode, a sequence of form edits or a parser that needs only the state at the end of a block. The next transition depends on the previous state, so a long history creates a chain of dependent memory reads. The kernel groups consecutive events into words. One lookup applies a whole word, and the word index can be computed independently of the current state. The same rows serve all histories in the call.

Each of A event rows maps S states to states. The kernel takes a batch of start states, event pointers and lengths. It writes one final byte per history in input order. Empty histories preserve their starts. The only state that survives the call is the supplied output. The method requires fixed transitions and no observable intermediate effects.

## Removing irrelevant prefixes

If the batch has at least 4A events, the kernel checks which individual rows are constant. Equal endpoints alone are insufficient. Comparing the row with itself shifted by one byte checks every adjacent pair. Once a constant event occurs, its value replaces the state from the entire preceding history. When such rows exist, the kernel looks back at most the last eight events plus one eighth of each history, clipped to its length.

Residual histories shorter than 16 events run directly. For longer histories of length n, a second check considers a suffix of length d equal to the smaller of 64 and the integer part of n divided by 4S. It skips this check for d below two. It also skips it when a small-table image check proves that every event is a permutation, since permutations preserve distinct states.

Two starting states, zero and S minus one, first traverse the suffix. If they remain distinct, no suffix within it can be constant. If they merge, the kernel checks **all** states. Starting with the last event's row F, prepending event e changes the map to `x -> F[table[e][x]]`. Induction gives the exact map of each tested suffix. Only an entirely constant map permits returning its value. A failed check leaves the residual history intact.

## Word construction and decoding

Let R be the remaining event count across unresolved histories. The row budget is the number of complete S-byte rows fitting in the smaller of 32 KiB and R/6 bytes. The implementation takes the largest width k among 8, 4 and 2 for which all A to the power k words fit. Otherwise it copies individual rows into one flat table if twice the alphabet size fits the row budget, or uses the original row pointers. These cutoffs are heuristics.

Rows are in base-A order, with the earliest event most significant. If two half words have indices i and j among r possibilities, their concatenation has index `i*r + j`. Its state entry is `right[left[x]]`. This proves correctness by doubling from the input rows. For example, let the two event rows be `(1,2,0)` and `(1,0,2)`. The word `0,1` has index 1 and row `(0,2,1)`. From state 2 it visits 0 and ends at 1.

For four events the kernel forms an integer with the first event in its least significant byte. Multiplication by `1 + 256*A` gives the two ordered pair indices in bytes 1 and 3, counting from zero. No carry enters either byte because every adjacent pair value is at most A squared minus one and A is at most 16 on this path. Multiplying the first pair by A squared and adding the second gives the word index.

For eight events, each quartet is multiplied by `1 + B + B² + B³` where `B = 256*A`. The fourth byte of the product holds the full quartet index. Lower coefficients cannot carry because even the four-digit index fits in a byte on this path. The two indices are combined in base A to the fourth power. Explicit shifts define byte order. The unsigned product is narrowed to its low 32 bits. Only complete words are read.

Four live histories advance independently by the largest common multiple of k that fits the shortest remaining length. Each lane stores its current state, remaining input and original output slot. The shortest lane finishes its fewer than k leftover events directly and is replaced from the back. This removes a lane even if the common length is zero. The last three or fewer histories use the same word rule separately.

## Resources and limits

For N total events and H histories, worst-case work is O(AS + N + H). The suffix maps cost O(Sd) per attempted history, with Sd bounded by n/4. Table construction writes at most three stages, each bounded by the byte budget. For five states, two permutation events and one 7,680-event history, the rule selects eight-event words. Construction writes 1,380 entries across the three stages and replay uses 960 word lookups. These counts exclude setup checks and index arithmetic.

The final bank has 32,768 bytes. If r half words are needed then `r*r*S <= 32768` and S is at least two. Thus r is at most 128 and the temporary bank needs at most the square root of `32768*256` bytes, below 3,072. Counting both banks, reset flags, both suffix buffers, 128 pointers and 128 lane records gives 40,704 bytes of arrays on a 64-bit pointer ABI with 24-byte lane records. The call chain also uses scalar locals. There is no recursion or heap allocation.

Large alphabets can disable composition. A small transition table may already fit comfortably in cache while the composed table displaces useful data. Short inputs, unequal lane lengths, failed suffix proofs and rarely used reset symbols can leave extra work. Exact repeated streams are processed independently. The bounds and example give no elapsed-time comparison.

## Verification

Link `kernel.c` and `check.c` as separate C11 translation units. The check uses a scalar reference and checks bytes surrounding the output. It covers the empty batch, maximum lengths and total event count, uneven lanes, reset positions, shared buffers, word-size cutoffs, permutations and a case where the two probes agree but the other states disagree. It also enumerates all 729 pairs of three-state maps with each start and every four-bit word repeated five times.
