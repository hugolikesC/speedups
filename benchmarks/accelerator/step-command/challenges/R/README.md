# Scheduled counter rotations and exact totals

Each case in `stress.py` gives a label, an initial tuple, a repeating schedule and an independently derived answer after a specified number of individual steps. All changes in a step use the previous tuple.

- **reflection** subtracts the initial million from negative one million in one step.
- **swaps** exchanges the first two counters and then the last two. Each pair rotates left. Two rotations and one more exchange leave the last two counters reversed.
- **orbits** rotates groups of three, five and seven by one, two and three places respectively at the chosen horizon. The remaining counter changes from 16 to 20 after an odd number of reflections.
- **endpoints** adds 32,768 to the first field and subtracts it from the second per pair of swaps. Exactly 2⁴⁸ pairs reach both signed 64-bit endpoints.
- **oddexchange** swaps two totals while subtracting 4i + 2 from both at counter i. From i = 1 through 2³¹ − 1 the deductions telescope to 2⁶³ − 2. The last exchange reverses the starting offsets.
- **drift** rotates three readings, subtracting 27 each step. The fourth field adds the old first reading. Every three original readings sum to 14, with one extra 8 at the end. The total drift deduction is 27 times the number of pairs of steps.
- **levels** accumulates old counters into their successors. Pascal’s identity gives the binomial coefficients of orders one through sixteen.
- **reversal** undoes eight successive scaled additions in reverse order, then swaps the first two fields. An odd number of complete periods puts 1 first. The remaining eight steps produce successive powers of negative one million. The state returns to its initial value after two complete periods.

Run `python3 -IBS -bb check.py` for independent integer matrix powers, literal short runs and a conservative bound on partial sums.
