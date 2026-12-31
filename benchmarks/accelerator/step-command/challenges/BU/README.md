# Independent blocks in repeating counter schedules

The formulas in `stress.py` use the step count t. Write M for 2⁶³ and C for the binomial coefficient.

- **crossed** interleaves two pairs. The second step undoes the first. Stopping after one gives (−999996, 6, −999995, −14).
- **latch** resets one field and reflects another every three steps. A full period followed by two steps gives (9, 0, −3, −9).
- **limits** cancels alternating adjustments in pairs. Opposite drifts of 16384 give (M − 1, 23, −M, −11).
- **staircase** adds the previous counter and an alternating bit. The total starts at −23 and gains C(t, 2) + floor(t/2), giving (M − 23, 2³², 0).
- **pascal** accumulates two independent chains. Pascal’s identity gives C(t, j) for j from 1 through 9, then 2(−1)ʲ C(t, j) for j from 1 through 7.
- **phaseweights** uses weights 1 through 16. Their sum is 136 and their first moment from position zero is 1360. After q full periods and 15 steps the answer is (t − 11, 2176 C(q, 2) + 1784q − 169, −8q − 15).
- **shears** reverses four large shears before translating. After q periods the answer is (M − 8, 7 − 13q, −11 + 7q).
- **rings** rotates groups of two, three and five counters. Each turn adds 0, 4 or −9 respectively. Add these whole-turn contributions to (1, 6), (5, 13, −5) and (85, 18, 2, 74, −36).

The checker powers homogeneous matrices independently, verifies 13 blocks in isolation and compares every formula with literal steps at horizons 0 through 33. It checks products and partial sums against the 4096-bit limit.
