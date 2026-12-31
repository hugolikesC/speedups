# Exact controls for reversible counter schedules

Five cases have an identity map over a full period. Their intermediate states still matter.

- **roundtrip** applies a translated quarter turn and its inverse. Two steps restore (17, −23).
- **reordered** undoes two different shears with a single inverse. Five steps leave the first two moves of the second period, giving (5, −14).
- **upperedge** joins four base-million digits and then undoes the additions in reverse. Three steps remain after complete periods. The prefixes are (9, 9223372, 9223372036854, 2⁶³ − 1).
- **widecycle** seeds two eight-slot lanes, fills them and reverses every update. After 10¹⁵ steps each lane again holds a zero followed by seven ones.
- **widepartial** stops eight steps earlier. For bases b of one million and negative one million respectively, each lane contains (bʲ − 1)/(b − 1) for j from 1 through 8.

The other schedules grow at most cubically. Write C(n, j) for a binomial coefficient.

- **loweredge** moves one counter between slots and deducts 10000 per step. After 922337203685477 steps the answer is (13, −2⁶³).
- **falling** subtracts five from the rate after each move. At n steps the answer is (−101 + 7n − 5C(n, 2), 7 − 5n).
- **swappedtotals** adds the old rate to the amount, the old increment to the rate and two to the increment per period. The odd final step exchanges the first two outputs. With k equal to half the tick count rounded up, the answer is (−7 + 3k + 2C(k, 2), 11 − 7k + 3C(k, 2) + 2C(k, 3), 3 + 2k).

The checker composes homogeneous matrices independently, checks signed endpoints and compares every short phase against literal simultaneous updates.
