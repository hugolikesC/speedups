# Prove shared endings and interleave the remaining histories

A stream of events drives a fixed finite-state table. Within a history, each transition needs the state returned by its predecessor. Two independent histories can progress side by side. If the last few events determine the result from every possible state, the preceding events need no replay at all.

The kernel takes immutable rows and histories, and writes one final state per history in the original order. All preparation and scratch space belong to one call. The method requires that only final states matter. For example, a batch of display controllers may need its final operating modes after replaying event logs. Skipping a prefix would be wrong if the caller also needed a record of each transition.

## Establishing a sufficient ending

For histories of at least 128 events, a backwards search examines up to the last eighth of the events. A constant row replaces any prior state with its sole output. Comparing adjacent entries across the whole row proves constancy. Each encountered row is classified at most once in the call. If a reset is found, replay can start just after it from the known state.

If there is no such reset and the length n is at least four times the state count S, the kernel tries a stronger test. It considers the last d events, where d is the smaller of 48 and the integer part of n divided by 32.

1. Follow state zero through the ending, saving the state after each event.
2. Enumerate the first event's outputs on all S possible entering states. Each distinct output needs just one check. A byte tag records which outputs have been seen for this history.
3. Advance each alternative until its state equals the saved state at the same event. From that point identical inputs force identical transitions. An alternative still different at the end disproves convergence. An insufficient work budget also abandons the test.

Only complete agreement authorizes a result. On failure the ordinary history remains intact. At most 128 histories use tags 1 through 128, keeping zero available for unseen entries.

A small lookup table uses three terminal bytes to suggest a previous history. A hit requires checking every byte of the previously proved ending, including the reset itself when applicable. Without a proof, both the complete event sequence and the start state must agree. A collision can cost a comparison or miss a reuse opportunity. It cannot certify a result. Copies use earlier independent results after replay finishes.

## Example

Let three event rows be U = (0, 1, 1), V = (2, 2, 0) and R = (1, 2, 0). U maps every state into {0, 1}, and V maps both of those states to 2. Thus U followed by V synchronizes the machine even though neither row is constant.

One check uses 128 histories of 2,048 events each. Their prefixes vary, but all end with U, V and 46 copies of R. Every answer is 0. Direct replay takes 262,144 transitions. In the kernel the first proof uses 48 transitions on the saved path, two other first-row entries and one additional step to reach agreement. The other 127 histories each compare 48 bytes against the proof. This count excludes row classification, searching, lookup, storage and output. A separate check changes a byte inside the ending while keeping the same lookup slot.

## Independent lanes

Remainders shorter than eight events use a scalar loop. Longer ones enter twelve approximate length classes, largest first. A stripe holds up to eight independent histories. The next stretch is as long as the shortest remaining history in the stripe. At every event the eight-way loop exposes eight independent table lookups. All lanes therefore advance in order without testing individual endpoints inside the stretch.

Each finished lane writes to its original output position. A surviving lane can move into the vacancy, carrying its state, next pointer and remaining length together. Refilling then continues until no work remains. At least one lane finishes per stretch. Empty histories retain their starts. No padded loads or distinct input addresses are required.

## Cost and limits

Let N be the total number of events, H the history count and A the alphabet size. Reset classification costs at most O(A × S). History comparisons examine at most N byte pairs. Each convergence attempt reads at most S first-row entries and d − 1 further saved-path entries. Alternative walks together use at most the integer part of n divided by eight transitions. The code reserves enough budget to finish an individual walk before starting it. Ordinary replay still costs at most N transitions. Including fixed tables, queueing and final copies gives O(A × S + N + H + 256) work.

Storage is fixed. There are 136 lane records, 128 unsigned proof lengths, 1,036 bytes of lookup and queue arrays, and either a 48-byte path or eight pointers and eight unsigned states in the helpers. With eight-byte pointers, four-byte unsigned integers and 24-byte lane records these arrays total under 5 KiB. There is no recursion or variable-size allocation.

Long independent histories can expose more instruction-level parallelism than a serial stream. Processor load capacity, register pressure and table locality determine whether wider stripes help. A dominant long history can leave other lanes idle. Permutations cannot converge for S greater than one. Irregular endings, unused reset symbols and short batches can pay for failed probes or preparation without saving transitions. The bounded search can miss an earlier useful reset.

## Checks

Link `check.c` and `kernel.c` as separate C11 translation units. The checker compares every answer with scalar execution and verifies guard bytes around the output. It enumerates all two-state, two-event tables and both starts for all six-event words, including an extended version. It also exercises zero histories, mixed lengths, input aliasing, maximum lengths and total input size, reset boundaries, delayed convergence, duplicate streams and a surviving exceptional state.
