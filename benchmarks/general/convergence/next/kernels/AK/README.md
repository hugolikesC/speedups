# Skipping repeated events in interleaved finite-state histories

Each history starts at its own byte state. Event e changes state x to table[e][x]. Only the final byte of each history is observable. This lets a replay engine omit a prefix whose influence is provably gone, jump around a cycle during a repeated event, and interleave the remaining work from independent histories.

Examples include a controller receiving repeated hold commands and a text scanner receiving stretches of the same character. The event tables may be arbitrary deterministic functions. The shortcuts would need additional information if the caller also wanted intermediate outputs or counts of transitions.

## Repeated events

The kernel probes 32-byte blocks. It checks the two endpoints and compares the first 31 bytes with the last 31. Equality means that every adjacent pair agrees. A uniform block at the current position extends by equal eight-byte chunks and then individual equal bytes. A later uniform block ends a literal span. Sampling can miss runs or leave some leading repeats inside a literal span. Those events are replayed normally. With a single-letter alphabet, the length already specifies the whole run.

For a run of length n let f be its transition row. The sequence starts at x and continues with f(x), f(f(x)) and so on. The kernel records each new state in order. If state k repeats the state at position j, determinism gives a cycle of length k − j. For any index m at or beyond k, the equivalent recorded index is j + ((m − j) mod (k − j)). At most S distinct states can be recorded. At position 256 a repeat is certain even for the largest table, so the stored positions fit in a byte.

One completed orbit can serve a later run with the same immutable row and any starting state on the orbit. If that state occurs at position r, use index r + n. A position entry is valid only if it falls inside the recorded prefix and that position contains the requested state. During a rebuild, this same test uses only positions already written in the current walk. Stale entries cannot create a false cycle. A walk that ends before finding a repeat invalidates the cache. Runs shorter than 32 use direct steps.

For example, let one event rotate states 0, 1, 2 and another swap 1 with 2 while leaving 0 alone. Starting at 0, forty-one rotations leave state 2 because 41 modulo 3 is 2. The swap then gives 1. Only three rotation steps are needed to discover the cycle, in addition to checking the input bytes.

## Prefix elimination

For a history of length n the kernel checks up to the last min(32, floor(n / 32)) events for a constant row. Each row examined is classified once per call. A constant row overwrites every possible incoming state, so only the events after that occurrence need replay.

If n is at least 256 and at least 8S, a second test takes the last w = min(128, floor(n / 32)) events. It simulates states zero and S − 1 and stores the path from zero. Different endpoints disprove convergence. If the endpoints agree, every other starting state must meet the stored path at the same event position. After meeting, the remaining transitions are identical. This covers every possible state entering the suffix. Reaching the end without meeting or exceeding the verification budget discards the entire guess and restores ordinary processing from the true start.

## Literal spans and bounds

A queued record holds the input cursor, remaining length, current state, original result index and length to the next run or end. Groups of six, four, two or one records advance through their shortest pending span. Their state chains are independent and each chain stays in input order. At least one span finishes. New leading runs are consumed before the next group is chosen. Completed records leave the queue in descending slot order, so a record moved from the end has already had its cursor updated. Results are written by original index. Empty histories retain their start, and the sole possible state for S = 1 is zero.

For N total events, H histories and A symbols, worst-case work is O(N + H + AS). Constant-row classification contributes at most AS byte comparisons. The suffix probe uses two paths of length w, a budget of floor(n / 4) further transitions and at most one extra path of length w before detecting exhaustion. Block discovery is linear in the bytes visited. A cold long run uses at most min(n, S) transition lookups and a reusable closed orbit needs none. The queue performs bounded work per completed span in addition to replaying literal bytes.

The workspace consists of 128 work records, one orbit, 256 row classifications, a 128-byte suffix path, six pointers and six byte states. On an ABI with eight-byte pointers, four-byte unsigned integers and usual alignment these objects total 4038 bytes even counting both helper arrays together. There are only fixed-size scalar locals beyond them. There is no recursion, dynamic allocation or persistent state. All block tests stay inside the supplied lengths, including the final partial block. The code reads input bytes without wider aligned loads.

Short histories can pay more for scheduling than they save. Irregular permutations may defeat every suffix test. Runs near the sampling stride can be missed, and switching between different rows or disjoint cycles evicts useful work. Even a successful jump must inspect the event bytes in a multi-letter alphabet. Six interleaved chains can increase register pressure, and uneven lengths can leave only one chain active.

## Verification

Link `check.c` separately with `kernel.c`. The checker compares every result against serial replay and checks untouched output bytes on both sides. It covers every one-letter function through four states, empty batches, exact buffer ends, shared inputs, run alignment and interruptions, suffixes with dissenting interior states, ragged histories, a 256-state cycle and the maximum total event count.

In the four-history check with 65536 rotations per history and one event symbol, the first walk records 256 states. The remaining three starts are on the same orbit. The resulting 256 transition lookups replace 262144 serial lookups in this specific case. The counts exclude the position checks and modular arithmetic and imply no elapsed-time comparison.
