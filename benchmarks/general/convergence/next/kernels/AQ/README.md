# Scheduled suffix proofs for finite-state histories

A history applies one transition row per event, in order, to its own starting state. Only the final state is observable. The kernel tries to prove that the last few events determine that state for **every** possible incoming state. Successful proofs can also settle other histories in the same call.

This is useful for bounded counters, control panels and discrete simulation models that can forget their earlier state. For example, on states 0 through 4, let F reverse the state order and let U add two with saturation at four. The suffix F U U F maps every input to zero. Neither individual row is constant. On the first 1,024-event history ending this way, the four-event probe applies 16 transitions. Checking the two rows for monotonicity and recording the result are additional work. Another history with the same ending can reuse the proof by comparing four event bytes.

## Scheduling and certification

Histories shorter than 16 events use a direct loop. For longer histories a constant final row settles the answer immediately. Row classifications are computed on demand and shared within a batch.

Histories of length n at least 64 are eligible for suffix probes. The first width starts at four. Each failed probe doubles the width, up to the smaller of 1,024 and floor(n / 16). A success supplies a width hint for the next attempt. A repeated success at the hinted width encourages a smaller probe. Failed searches skip the next one, three and then seven eligible histories, staying at seven until a success. The schedule affects how often proofs are attempted.

Each probe starts four trajectories at 0, floor(S / 3), floor(2S / 3) and S − 1. Disagreement disproves independence. Agreement needs one of these certificates.

* At most four states means the sample covers every state.
* A constant transition discards all preceding state. Only the suffix beginning at the last such transition needs to be saved.
* A composition of nondecreasing and nonincreasing rows is itself nondecreasing or nonincreasing. If both extreme inputs reach the same state, every intervening input does too.
* For other rows, propagate the complete set of possible states from the start of the probe. Compact duplicates after 1, 2, 4 and subsequent powers of two events. Equal states have identical futures, so retaining extra copies between compactions is harmless. In-place compaction writes only at or behind the current read position. A singleton image stays a singleton. Its final state is the sampled answer. The proof still covers the entire tested suffix, including events before the collapse.

For example, the row (0, 0, 2, 0, 0) sends all four samples to zero but retains state 2 indefinitely. Neither its endpoints nor its sample agreement justify reuse. The exact check rejects it or runs out of credit. Both outcomes leave the full history available for evaluation.

## Reuse and remaining work

One representative per final event records either a proven suffix length or zero. Reuse requires exact byte equality for that suffix. With zero proof length, the starts, lengths and complete event sequences must agree. A copied history never becomes a representative. Copies are filled after the original answers have been computed, preserving request order.

Remaining histories advance in four independent lanes until the shortest lane ends. Completed lanes are removed in descending index order. Each replacement has either already advanced this round or was waiting outside the group. The last one to three histories run separately.

For at most 16 symbols, the kernel can build two-event maps. Each entry for a, b and state x is the result of applying a then b. The maps require S × A² bytes, capped at 16 KiB, and construction requires at least 256 + 16 × S × A² residual events. Only complete pairs are read. Any odd event uses the original table. All state is local to the call.

## Bounds and limitations

For T input events and H histories, work is O(T + H + AS) with the stated bounds. Probe widths sum to less than twice the maximum attempted width. The four trajectories together use at most n / 2 transitions. A separate shared credit limits exact image propagation to floor(n / 2) state transitions per history. Each image initialization is followed by at least S charged transitions. The largest width requires at most 11 compaction epochs, so the byte markers cannot wrap. Row classification costs O(S) once per encountered symbol. Each history makes at most one comparison against an earlier event sequence. Failed probes, classification, pair setup, comparisons and copies all add costs.

On a platform with eight-byte pointers and four-byte unsigned integers, fixed arrays in the outer function occupy 4,224 bytes including 128 padded job records. The pair stage adds 18,432 bytes. The proof stage instead adds 512 bytes. These arrays plus scalar locals and ordinary call frames fit comfortably within 96 KiB. There is no recursion, variable-length storage or retained index.

Permutations preserve distinctions and can waste every probe. A change in behavior during a skipped interval can hide useful short suffixes. A large alphabet can prevent pairing. Repeated near-identical histories may incur long byte comparisons and still need a complete evaluation. These are work and storage arguments, with no elapsed performance claim.

## Verification

Link `check.c` and `kernel.c` as separate C11 translation units. The reference applies every transition serially. Checks cover all 729 pairs of three-state maps with every four-event tail and starting state after a fixed prefix, false sample agreement, exhausted proof credit, reversals, noncommuting event pairs, uneven lane exits, duplicate histories, overlapping input buffers, empty inputs, maximum lengths and output guards.
