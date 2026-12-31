# Exact affine updates with reusable buffers

For fewer than two periods, the engine applies at most 31 steps directly. A single step fits signed 64-bit arithmetic because its absolute sum is at most 16 trillion plus one million.

For longer runs, each step multiplies the accumulated transform on the left. This preserves schedule order. Squaring doubles the represented period count. Applying powers for set bits advances exactly the requested whole periods, then the engine runs the remaining steps individually. A pure translation can scale its displacement once when each offset has 50 spare bits. That covers every permitted multiplier, and each field moves monotonically between the checked endpoints.

Separate input and output buffers swap after each operation. One temporary holds products. Completed entries exceeding 4,096 bits trigger rejection. Summing up to 16 products and a bias needs at most 8,197 bits before cancellation.

For d fields, L steps per period and t ticks, the engine uses O(d²) integer storage and O(d³ (L + log(t + 1))) arithmetic operations.
