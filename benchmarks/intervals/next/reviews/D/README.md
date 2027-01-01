# Checking ordered stock changes on a packing line

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` with trusted source files and Python 3.10 or later. The script checks both evaluators against a separate calculation. It reports calls by operation and exits with a failure if an answer differs.

A station moves a signed number of trays according to the controller mode. Tray capacity depends on absolute position. The same command object appears at stations of different capacities. Each answer records the final mode, step count, net stock movement, minimum and maximum balances, sum of balances after each step and a Boolean for a negative balance. These profiles depend on order. Joining two profiles shifts each balance in the second by the net movement in the first.

The ordinary line has 238 stations and a block width of 13. Unaligned intervals exercise ordered block combinations. Edits cross cached window boundaries and change the last, incomplete block. Some batches write the same station several times before the next full read.

The adversarial line has 69 stations and 25 modes. A warmup path enters a seven-phase cycle. Other paths reach a different phase or enter a previously visited warmup path. A cached route can therefore take longer to reach its chosen cycle boundary than the next request lasts. The test stops before, at and beyond that boundary, changes the cycle direction, repeats from every mode and revisits commands after clearing the evaluator.

## Independent calculation

The oracle accumulates literal balances for ordinary intervals. For a repeated station, every controller in these fixtures reaches a cycle within eight steps. Its period divides 14. The oracle checks that steps 8 and 22 end in the same mode. Each later 14-step segment shifts the first segment by another copy of its net change. The first and last complete segments bound every intermediate balance at the same phase. An arithmetic series gives the sum, with the remaining partial segment handled separately. This covers up to 2⁶³ − 1 visits without using the evaluator's route cache.

The verifier checks exact types, the supplied empty identity and every retained reply. Opaque inputs and contributions reject hashing, comparisons and truth tests.

## Results and limits

Both evaluators matched the oracle on the following calls. Counts are per evaluator.

| Stream | Query | Repeat | Replace | Clear | Replies checked again |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ordinary | 198 | 13 | 8 | 1 | 211 |
| Adversarial | 84 | 344 | 3 | 1 | 428 |

These fixtures cover selected controllers and two block widths. The fixed-period calculation relies on the stated controller structure. A remaining cost in the candidate arises when a new repeat count ends before the stored route reaches its cycle boundary. It can walk one cached edge per step even after a longer request has populated the route. The checks make no timing claim.
