# Grouping equivalent events into multi-step transitions

A finite-state processor often accepts many event codes with identical behavior. For example, many input characters may make exactly the same change in every state of a tokenizer. A small number of distinct transition rows can make it practical to tabulate short sequences of events.

`kernel` returns one final state per history. It assumes the supplied indices are valid, the output is disjoint from the inputs, and only the final state is observable. Input rows and streams can overlap. The interface admits 1 to 256 states and symbols, up to 128 histories, 65,536 events per history and 262,144 events in total. Empty histories return their starting states. A one-state machine needs no transitions.

## Reducing the remaining work

For a history of length n at least 32, inspect its last transition and prepend up to the smaller of 16 and floor(n / (8S)) earlier transitions, where S is the state count. If the current suffix has map F and the preceding row is T, the longer suffix has map x ↦ F(T(x)). A constant map proves the answer independently of the entire prefix. If this test fails, it leaves the history untouched.

When the unresolved event count reaches both 1,024 and the number of transition table entries, check for individual constant rows. If any exist, search the final eighth of each unresolved stream backwards. At a hit, the state immediately after that event is known. Only later events remain.

## Collapsing the alphabet

Let M be the remaining event count. When M is at least 1,024 and at least 32S, attempt to group identical rows. Three sampled entries choose a bucket. Equality requires a shared row address or comparison of all S bytes. A collision cannot justify a merge. Abandon grouping after 3A candidate comparisons for A symbols, or if even a two-event table would exceed the budget of min(16,384, floor(M / 8)) bytes.

With K distinct maps, choose the largest width w from two through four for which S times K to the power w fits. Each word of w class numbers has a base-K index. Append class j to prefix i by placing the composition x ↦ Tⱼ(Pᵢ(x)) at index iK + j. Descending traversal preserves every needed prefix. A destination is always at or above its source. The sole in-place case, i = j = 0, reads each source state before replacing its own entry. Induction gives the exact transition for every block.

Precompute each raw symbol's byte offset contribution at each position. Summing these contributions identifies a block row independently of the current state. One state-dependent lookup applies that row. A short remainder uses the original transitions.

For example, let events 0 and 2 map the three states to (1, 2, 0), and event 1 to (0, 2, 1). With width four, (2, 1, 0, 0) becomes the binary class sequence (0, 1, 0, 0). Row four is (1, 0, 2). Starting at zero therefore gives one. The complete four-event table takes 48 bytes.

If every symbol has the same map, repeated squaring produces its first 17 powers of two. Applying the powers selected by the remaining length handles even 65,536 events. If grouping is unavailable, four independent histories advance to the next lane completion. Each cursor records exactly its processed prefix. Finished lanes are removed and the final few histories run individually.

## Costs and limits

For N input events and H histories, total worst-case work is O(H + N + AS). With K at least two, all expansion stages together write less than twice the final table size. One class needs 17S bytes. The 16 KiB budget and S at least two bound accepted class counts by 90. Block offsets and state indices together stay below 16,384.

For two 65,536-event streams with 64 states and four distinct permutation rows, width four gives 32,768 dependent block transitions. Building the successive rows writes 21,760 bytes. Each event still requires a symbol read and an offset lookup. Suffix tests, row comparisons, setup and cache pressure can erase the benefit. Short streams, distinct symbols, reset events far from the end and already well-interleaved workloads can favor a direct loop.

The largest local object contains 16,384 map bytes and 2,048 offset bytes. With four-byte unsigned integers, the history arrays take 640 bytes. The reset flags use 256 bytes, suffix scratch uses 512 and the class builder uses 768. Even counting all these simultaneously gives 20,608 bytes of arrays, with only scalar locals and ordinary call overhead beyond them. No state survives a call.

## Verification

Compile `kernel.c` and `check.c` as separate C11 translation units and link them together. The deterministic check compares a scalar reference and output canaries. It includes every binary two-state table and word through length six, empty batches, repeated and aliased inputs, unequal lengths, reset boundaries, conflicting bucket samples, table-capacity boundaries and maximum-size histories.
