# Keep disjoint byte searches separate

A batch search may combine windows for the same word. Removing a gap can create a match by joining the end of one window to the start of another. Even touching windows can split a real match that belongs to neither request.

In `aaaa!aaaa`, each four-byte run contains two overlapping copies of `aaa`. Deleting the separator produces six matches instead of four.

The twelve batches include empty windows, a word split across three fragments, binary data using every byte, and all word lengths from one through 64. Two larger batches vary the outer endpoints while leaving a fixed gap. One has dense periodic matches. The other hides a complete copy of the word inside the gap.
