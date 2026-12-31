# A single wide integer in a batch

Each valid batch contains one 300-bit scalar. It appears alone, first, between other operations or last in a full 128-line request. One result is negative. Small neighbours make missing lines and misplaced digits visible. Two batches mix all four operations. The inputs cover both line endings with and without a final newline.

The fixtures use triangular numbers, fourth powers, a triangular region and five independent indices. Each total is a polynomial of degree at most six in the range size. The checker sums tiny instances at zero through six and uses finite differences to recover the large answers independently. It compares every output byte.

A negative step count and a short table row each invalidate a batch after two valid requests. A bad starting state and extra JSON on one line also require rejection without output.
