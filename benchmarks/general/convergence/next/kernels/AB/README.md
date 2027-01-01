# Certifying a common final state in the tail of an event history

Each event selects a row of a finite transition table. The current state indexes that row to give the next state. Only the last state of each history is observable. This lets a batch processor skip an entire prefix if every possible state entering the remaining suffix ends at the same value.

For example, consider four queue levels and a service event with row `[0, 0, 1, 2]`. Three consecutive services leave the queue empty from every starting level. No individual service is a reset. A scanner, a simulation and a rules engine can all use the same argument if the state contains everything that determines future transitions. It would be insufficient for replay that also needed intermediate output or transition counts.

## Proving convergence

The kernel tries short suffixes first and grows their lengths roughly fourfold. It classifies each encountered table row at most once per call. Three observations make a proof possible.

1. A constant row erases all prior state. Starting with its common value and applying the later events in forward order gives the answer.
2. A composition of nondecreasing and nonincreasing maps on a chain is itself nondecreasing or nonincreasing. Its two endpoint images bracket every result, even when the order reverses. Equality proves convergence. This test applies to the rows of the attempted suffix alone.
3. For a general map, different endpoint images rule out convergence, but equal ones can be misleading. For example, `[0, 1, 2, 0]` leaves the two interior states distinct. The general proof starts with all states. While there are more than eight, it maps the current set and retains one copy of each successor. The remaining event count is a distinct positive stamp for each step, so stale marks cannot hide a successor. The write cursor never passes the read cursor. Once at most eight states remain, the kernel follows them directly in four or eight independent lanes. Duplicating a state to fill spare lanes preserves the set of possible answers. All final values must agree.

For small general tables the full set fits in the lanes immediately. For larger ones the endpoint test precedes set construction. The most recent proof is reusable when an exact byte comparison finds the same complete suffix in another history. The new history can have a different length, prefix and initial state. No proof or input pointer survives the call.

## When proof fails

Any unproved history enters a work list with its original start and event pointer. Up to eight histories advance in parallel in an ordinary C loop. The shortest active length sets the iteration count, so every indexed byte exists. After each pass the kernel writes completed states to their original slots, compacts unfinished histories and fills vacancies. A single remaining history runs directly. Padded lanes duplicate valid work and never write a result. Empty histories return their starts. A one-state table needs only zero outputs.

## Bounds and tradeoffs

Let N be the total event count, H the history count, A the alphabet size and S the state count. The following limits control speculative work.

- Only histories of length n at least 128 try a proof. Maximum probe length is the smaller of 1,024 and floor(n/16). After two consecutive failed attempts on histories, the immediate eight events still get checked. A deeper search resumes after every eighth miss or a new proof.
- Newly inspected rows cost S credits each. Eligible uncached histories contribute floor(n/2) credits to a shared allowance. Row classification takes O(min(A S, N)) work. A depleted allowance simply sends the history to ordinary execution.
- Each history tries at most four lengths. The smaller lengths form a geometric series. There are at most floor(n/4) state visits in the compaction loops combined. Initializing the bounded scratch arrays, inspecting row tags, following the remaining lanes and comparing a saved suffix all count toward setup and execution.
- Ordinary execution processes each remaining event once per real lane. Padding at most doubles this work. Each pass finishes at least one history. Total worst-case work is O(A + H + N) for the supported state and alphabet bounds.

The kernel's local arrays use 256 bytes for row tags, 256 bytes for states, 512 bytes for stamps and eight lane records. With eight-byte pointers and four-byte unsigned integers the records typically add 192 bytes. The remaining storage consists of scalar locals and fixed call frames. There is no recursion or allocation proportional to history length.

In the four-level service case in the checks, 24 histories contain 46,398 events. The first 8,192-event history uses an eight-event proof with 16 endpoint updates. The other 23 histories each compare eight bytes with the saved suffix. This count excludes classification, control flow and output writes. On permutations or histories that lose their starting state only very late in a long probe, the proof may cost extra work before full replay. Short histories and uneven final batches may offer few independent lanes.

## Checking

Compile `kernel.c` and `check.c` together as C11. The checker compares every output byte with a scalar replay and verifies guard bytes. It exercises every pair of two- and three-state transition rows on selected histories, maximum input sizes, empty and overlapping inputs, rank changes, late resets, misleading endpoint equality and near matches to a saved suffix.
