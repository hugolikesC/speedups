# Which departure earns the reward?

Each step earns the reward at its starting state. Stopping on a bonus state leaves that bonus unclaimed. The seven-state cycle tests arrival, departure and exact wraparound. Two interleaved cycles match after a phase shift, except that one earns an extra 125,000 per step.

Other cases use backward jumps, merging branches and a 6,000-state cycle whose large signed rewards average one per step. A 4,097-state approach ends with a positive million immediately before a negative million. Small changes to the first charge also test both signed 64-bit limits and their neighbours.

Seven requests on 4,096 states need only eleven direct steps, so index construction can dominate. The expected answers use counts, finite sums and cancellation between successive states. The checker independently composes blocks of doubling length and replays every request of at most 6,001 steps literally.
