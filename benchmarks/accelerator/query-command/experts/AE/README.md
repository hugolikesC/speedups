# Summing size changes along two links

Match each left destination to every right source with the same page ID. A link contributes target bytes minus source bytes. Multiplying consecutive changes gives a signed contribution in squared bytes.

Up to 64 candidate pairs are checked directly. Otherwise the smaller input supplies group sums by middle page. Distributivity preserves duplicates and cancellation. Compact key spans use an array indexed from the minimum key. Wider spans use a map. Expected work is linear in the two input lengths, with space proportional to the smaller length.

Each change has magnitude at most two million. A group sum is bounded by 32,768,000,000. Each pair contributes at most four trillion in magnitude, so batches representing at most 2,305,843 pairs fit signed 64-bit arithmetic throughout. Arbitrary-precision integers combine batches. A single shared key uses arbitrary precision to multiply the two group sums directly.
