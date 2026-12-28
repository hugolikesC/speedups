# Test reflected schedules in the units the samples can reach

The direct and proposed implementations agreed with independent replay on
all 83,340 records in 313 jobs. The main limitation was a missed shortcut.
Changing units can turn an immediate answer into a sequence of Euclidean
reductions even when the rounded observations stay the same.

Consider a rotary conveyor with 65,536 encoder ticks per turn. An inspection
station accepts the first 32,768 ticks. A batch starts at tick 29,312 and
advances by 27,200 ticks between each of 500 inspections. Every inspection
lands on a multiple of 64. Counting in units of 64 gives a period of 1,024,
a starting position of 458 and a step of 425.

The proposed half-period test adds the first and last positions and one.
In ticks that sum is odd, so it cannot be a multiple of the even period.
In the coarser units the sum is exactly 208 periods. Reflected positions
land in opposite halves and exactly 250 inspections succeed. The same
reasoning works when the acceptance region wraps around the origin.

## Two exact shortcuts

Both paths already compute a greatest common divisor for period reduction
on longer records that miss the initial shortcuts. The two small functions
in `audit.py` demonstrate how to use that divisor before the general
descent. They return a complete record when their condition holds and
decline otherwise.

**Periodic sampling.** Let M be the period, A the step and B the starting
phase minus the opening. Write g = gcd(M, A), m = M/g, a = A/g and
B = g s + r with 0 ≤ r < g. At index i the residue in the original units is

```
g ((s + i a) mod m) + r
```

For a pulse of width W the reachable positions inside it have coarse
indices below w = ceil((W − r)/g). Thus w equal to zero or m decides the
entire batch, including some partial pulses. If 2w = m and
2s + (n − 1)a + 1 is a multiple of m, each pair of coarse residues sums to
m − 1. One member hits and one misses. Since m is even, no residue can
pair with itself. The next phase is still computed in the original units.

**Separate allocations.** Take g = gcd(block size, change) and let m be
the block size divided by g. Replace each size S by ceil(S/g). This keeps
the block count because the least integer k with k m ≥ ceil(S/g) is also
the least with k g m ≥ S. The rounded sizes form an arithmetic progression
since the change is divisible by g. Only the first and last are needed.
When their sum is q m + 1, every reflected pair occupies q + 1 blocks.
Indeed, subtracting one from both sizes makes their remainders sum to
m − 1. Summing over all n indices and halving counts a possible middle
index correctly. Compute slack from the original sizes.

For example, start at 67,712 bytes and increase by 27,200 bytes before each
of 500 allocations in blocks of 65,536 bytes. The first and last sizes sum
to 210 blocks plus 64 bytes. The raw test expects one extra byte. In units
of 64 the pair occupies 211 blocks, giving 52,750 blocks in total.

## Stress cases and work bound

The unit tests compare six schedules in coarse units with three finer
representations each, for both sampling and allocation. They include a
nonzero starting residue, a pulse one tick short of half a turn, and a
scale factor of 2 to the power 130. The checks retain the original block
counts and hits while separately accounting for changes to final size,
slack and phase. All 36 finer records missed the initial pairing test and
passed the projected test.

Five schedules use successive terms a and m of the recurrence starting
at 1 and 2 with each new term twice the latest plus the previous term.
Choose even m, even n at most m/2 and starting values satisfying the two
coarse pairing conditions. The finer storage schedules enter the general
tail because the nearest-period test keeps all n terms. Along this descent
the slope ratio stays between 2/5 and 1/2. The Euclidean remainder recovers
the preceding term of the recurrence. Each normalized intercept is
nonnegative, so a round with k terms leaves at least floor(2k/5) terms.
Iterating that lower bound until at most four remain gives the following
minimum number of rounds per finer storage record.

| Coarse modulus | Step | Records in the sum | Minimum tail rounds |
| --- | --- | --- | --- |
| 12 | 5 | 6 | 1 |
| 70 | 29 | 34 | 3 |
| 408 | 169 | 204 | 4 |
| 2378 | 985 | 1188 | 6 |
| 13860 | 5741 | 6930 | 8 |

The projected test avoids these rounds. It still pays for the divisor and
integer arithmetic. The bound follows from the loop equations and is
independent of elapsed time.

## Coverage and limits

Run `audit.py` with Python 3.10 or later and the trusted source files
`trial.py` and `improved.py` as its two arguments. Replay tests pixel
centers by integer inequalities, allocates versions individually, advances
one phase at a time and interpolates brightness with endpoint weights.
All comparisons check nested types and order. The audit rechecks 66 pairs
of earlier replies after processing later jobs.

The small sweep covers all ordered edge pairs at coordinates −2 through 2
for heights 1 through 6 and every internal row window. It also covers
growth and reversal for blocks of 1 through 8 bytes, every relative phase
and width for periods 1 through 8, and all interruption points for fades
of duration 1 through 17 across a small brightness range. Additional tests
include empty schedules, translations by large integers and wrapped pulses.

| Path | Eligible records | Projected answers verified | Outside initial shortcuts |
| --- | --- | --- | --- |
| Allocation | 8666 | 2976 | 1746 |
| Sampling | 26164 | 12842 | 5860 |

Eligibility requires more than four changing allocations or more than two
samples. The final column excludes raw endpoint matches and empty or full
raw pulses. It counts additional answers the projection can establish.
Some already finish cheaply through complete periods. The sweep deliberately
includes many small periods, so these fractions cannot predict application
hit rates.

A practical implementation could skip projection for g = 1 and reuse g
when falling back. The additional divisions can outweigh a short descent,
especially when the projected endpoint test also fails. Neither this
shortcut nor the original fold can replace individual outputs when every
sample must be delivered.
