# Predicting a failed check in print preflight

**Verdict — niche result.** The two-observation predictor is correct on these
inputs, and its bound on extra calls survives. Stable positions can save
most checks. Simple policies beat it on several such streams. Alternating
a cover defect with a deep defect erases its savings and causes 240 table
writes in 240 jobs. Checking the cover before learning helps when both kinds
of defect recur.

## Independent transfer

A synthetic job contains ordered, immutable strips. The press accepts a job
when every strip has mean ink density at most 128. Each predicate sums
the entire byte string and compares with 128 times its length. The result
is one Boolean per job. The identity of the first bad strip is unobservable.
A diagnostic that must name that strip could give the wrong answer under
reordering.

All policies receive the same rows, arrive cold and have no future data.
Forward and reverse are plain loops. Last tries the previous rejection
index. Head-last and head-back test strip one first, retaining a previous
front or back offset when the first strip fails. They learn after one
failure in the rest of the row. Each is a separate fixed policy. Reviewed
uses the original predictor with eight slots and depth eight.

## One change to the predictor

`Shield` tests strip one before looking up the slot. On failure it leaves
the prediction and any partial training untouched. Otherwise it applies
two-observation learning to the remaining checks, keeping the depth
threshold relative to the original job. There is no suffix copy. It
skips the cover and any successful probe during the ordinary scan. A
failed predicate suffices to reject, and acceptance still requires all
positions to pass exactly once.

A passing probe adds a call only if the ordinary first rejection would
come earlier. For each such miss the predictor spends two disjoint
training rows of at least eight direct calls each plus a miss row of
at least two direct calls. The prediction is cleared without retraining.
Thus for C direct calls the modified policy adds at most floor(C / 18)
calls on every cold prefix. The trap below attains equality. This bound
counts excess calls before crediting any savings.

## Results

Each row is a separate 240-job stream. Entries count actual predicate
calls, including speculative checks and training.

| Stream | Forward | Reverse | Last | Head-last | Head-back | Reviewed | Shield |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixed rank 24 | 5760 | 3120 | 263 | 502 | 5908 | 286 | 524 |
| Alternating ranks 24 and 1 | 3000 | 5880 | 3120 | 382 | 3028 | 3000 | 404 |
| Last strip | 8640 | 240 | 8640 | 8640 | 508 | 303 | 541 |
| Four back-relative layouts | 3283 | 6151 | 3386 | 3314 | 1271 | 3022 | 1624 |
| Mixed layouts | 3104 | 6330 | 2786 | 2239 | 2159 | 2860 | 1561 |
| Trap and heavy trap, each | 1440 | 2640 | 960 | 1040 | 1040 | 1520 | 1520 |
| Clean | 8640 | 8640 | 8640 | 8640 | 8640 | 8640 | 8640 |

Layouts interleave four contexts with 96 cover defects, 128 deep defects
and 16 accepted jobs. In the mixed stream two layouts have front-relative
defects and two have back-relative defects. Shield saved 1299 checks
against Reviewed and 598 against the best fixed rival, Head-back. A known
back anchor favors Head-back alone. On fixed rank 24, always checking
the cover costs Shield one extra call on each of 238 successful probes.

### Discovery and maintenance

Each ordinary stream supplies 8640 strips of 32 bytes, or 276480 bytes
built once. Each trap supplies 3840 strips. Every adaptive policy
initializes eight empty slots per stream, retaining at most one integer
or offset pair per slot. Forward and reverse have no learner. Counts below
are for the mixed stream and include the initial learning phase. A read
includes one modulo lookup. Each pair comparison tests both coordinates.

| Policy | Bytes summed | Reads | Writes | Pairs created | Pairs compared | Probes | Stops |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Forward | 99328 | 0 | 0 | 0 | 0 | 0 | 0 |
| Last | 89152 | 240 | 216 | 0 | 0 | 126 | 24 |
| Head-last | 71648 | 144 | 89 | 0 | 0 | 125 | 55 |
| Head-back | 69088 | 144 | 90 | 0 | 0 | 125 | 54 |
| Reviewed | 91520 | 240 | 192 | 81 | 32 | 46 | 15 |
| Shield | 49952 | 144 | 54 | 19 | 19 | 106 | 90 |

The trap repeats ranks 8, 8, 2. On each third job the eighth strip
passes. Making only these 80 strips 4096 bytes changes supplied bytes
from 122880 to 448000. Forward still sums 46080 bytes. Reviewed and
Shield each sum 373760, even though excess calls are only 80 of 1440.
Last makes the fewest calls but sums 355840 bytes. The original optional
32-byte veto restores 46080 with 80 extra length checks and 80 vetoes.
Use it where this known cost floor applies.

Use direct order for cheap predicates or mostly clean jobs. In the mixed
stream Shield's extra control work over direct must cost less than 1543
avoided checks, including 49376 bytes of summation. End-to-end work also
includes obtaining the strips. The harness reports logical work with
separate verification, without claiming a timing crossover.

## Replay

Run `python3 -B independent.py` alone, or append the reviewed directory
as an argument to include its original Predictor and the veto check.
The harness checks each verdict against a full evaluation, detects
duplicate position visits, checks prefix bounds, and compares complete
ordered replies with recycled tickets after the learners are released.
Additional cases cover empty and short jobs, repeated values, multiple
failures, changing lengths and colliding context slots.
