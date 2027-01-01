# Folding repeated endings in finite-state histories

A machine can advance through an arbitrarily long sequence of ticks without forgetting its starting state. A three-position dial, for example, can rotate forever. Checking whether its last few events bring every state together cannot skip any of those rotations. When the same short sequence recurs at the end, we can instead compute its action on every possible state and square that action for each confirmed doubling of the sequence.

The same approach applies to repeated idle reports in a controller, periodic simulation steps and repeated runs of blank input in a scanner. It requires deterministic transition tables and a caller interested only in the final states. Intermediate actions or externally visible side effects would need additional handling.

## Interface

Link `kernel.c` as a separate C11 translation unit. The single entry point takes a state count S, alphabet size A, A pointers to rows of S bytes, a history count H, starting states, event pointers, lengths and output bytes, in that order. States and symbols are zero based. Both counts S and A are in 1–256. A batch contains at most 128 histories of at most 65,536 events each and at most 262,144 events in total. Input buffers may overlap one another. The caller supplies a separate result buffer of H bytes.

Each event selects a row, then the current state selects a byte from that row. The kernel preserves history order and returns the starting state for an empty history. All workspace is local to one call.

## How the reduction works

For a word W, let F(W) map each possible entering state to its state after W. For adjacent words U and V, the action of UV on x is F(V)(F(U)(x)). The kernel separates a suffix with map M from a prefix that still needs evaluation. Its invariant is that applying M to the final state of the remaining prefix gives the requested result.

For histories of at least 96 bytes and at least 16 events per state, a period probe compares the last 32 bytes with the same span displaced by one through eight bytes. The first matching displacement selects a candidate word length. The probe is only a selection rule. Every group of bytes removed by folding is separately justified.

1. Start with the last row. Prepending a symbol with row R replaces M(x) by M(R(x)). Alternate scratch buffers so that every lookup reads the old map. This builds the action of the final word.
2. If the equally long preceding block matches the current block byte for byte, double the span and set the next map to M(M(x)). Save each power. At any point, a map with all S entries equal determines the answer for every possible prefix.
3. After doubling stops, try smaller saved spans in descending order. Accept one only if the bytes immediately before the current cut match the terminal block of that length. Every accepted block is a power of the same word. Its map therefore commutes with the accumulated power, allowing an in-place update. Other transition maps need not commute.
4. Evaluate the remaining prefix and use its state to index the saved map. If the prefix is empty, use the original start. A failed comparison simply leaves more work for the prefix loop.

For the dial with tick row (1, 2, 0), 100 ticks decompose into 64, 32 and 4. Six squarings and two extra compositions produce 24 map entries. The combined map equals one tick, taking state 2 to 0. The direct loop makes 100 transitions. These counts omit byte comparisons, map copies, setup and dispatch.

## Other endings and residual work

If no period is selected, a long history gets a bounded test on its last w events, where w is the smaller of 48 and the integer part of n divided by 2S. Windows shorter than two events are skipped. Simulate states 0 and S−1 until they agree or the window ends. If they disagree at the end, that window cannot have a constant map. Agreement merely permits the full map construction. Only equality across all S entries allows dropping a nonempty unknown prefix. Even a nonconstant map remains valid for the exact suffix it describes.

When the total event count covers the table size, the kernel also marks constant rows. A known reset in either of the last two positions bypasses the map probe. Otherwise removing a suffix can expose a much earlier reset. For a remaining prefix of length r at least 16, the backward search checks up to 8 plus the integer part of r/8 events. A reset fixes the state immediately after it regardless of the history before it. Missing one outside the search window affects only the work done.

Short residuals run directly. The queue advances four independent longer prefixes to the next completion, removes finished entries from right to left and keeps the original output index with each surviving entry. Any final one to three prefixes run serially. Each retained event is applied once in order during this final evaluation.

## Bounds and tradeoffs

For n events and a candidate word of length d, folding takes O(S(d + log n)) map work. Doubling and descending refinement compare geometrically spaced spans totaling O(n) bytes. The logarithm has at most 16 levels and folding requires n at least 16S. The other probe has Sw at most n/2. Table classification costs at most the batch event count when enabled. Total worst-case work under the stated bounds is linear in events plus histories.

The byte arrays occupy 37,632 bytes across the deepest call chain. There are also 128 queued job records and 17 power pointers. With 32-byte records and eight-byte pointers these arrays total 41,864 bytes, plus scalar locals and call overhead. There is no recursion, dynamic allocation or retained cache. The largest possible doubling starts at one byte and ends at 65,536, fitting 16 square buffers and the base map. Length checks bound each comparison to the actual bytes available.

Unstructured permutations can pay for a failed probe and still need every transition. Short repeats, long periods and noisy endings may give little reuse. Equality of two probe states can trigger full map construction even when a middle state never merges. Comparing a long run still reads its bytes, and building maps for many states can cost more than following a single state.

## Checks

Compile and run with `clang -std=c11 -Wall -Wextra -Werror -O2 kernel.c check.c -o check` and `./check`. The deterministic check compares with serial replay and checks bytes outside the output. It covers all two-state binary tables and words through length five, overlapping inputs, unequal lengths, periodic and interrupted endings, misleading endpoint agreement, resets, empty batches, all 256 state and symbol values and the maximum event budget.
