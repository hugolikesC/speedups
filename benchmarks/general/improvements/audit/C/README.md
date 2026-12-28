# One delayed frame can force a full mask conversion

An almost periodic selection schedule can be expensive to label even if only one gap changes. With six rotating lanes, a schedule selecting every fourth frame needs a 12-byte pattern. Delay one gap by a tick in the middle and the reviewed implementation can combine all 8,193 mask bytes with destination labels. A bounded check of the accumulator phase can recover two long repeating regions.

## What the audit checks

Run `python3 -B audit.py trial.py improved.py` with the two source locations in that order. The audit compares both complete replies with a separate reference, checks nested types and order, then revisits every saved pair after all later calls. It checks 4,589 inputs, with no discrepancies observed.

* **Frames** account for 4,493 inputs. The reference computes the cumulative selection count on either side of each tick and sums actual selected frame numbers. The small enumeration covers every valid increment and phase for bases 1 through 8 and every length from zero through twice the base plus two, varying the lane configuration. Additional cases perturb six rational rates in both directions. Splitting a job at the returned cursor must preserve the joined bytes, counts and sum. Scaling the phase units while adding a subunit offset must preserve decisions. Complementary schedules must select disjoint sets covering the entire job.
* **Outlines** account for 46 inputs. The reference rounds the two coordinates independently at each pixel and sums the cross products of successive unit steps. The tests subdivide straight edges at exact integer points, translate paths by large offsets and swap axes. Swapping exchanges the direction coordinates and negates the signed area. Repeated points and half ties are included.
* **Indexes** account for 50 inputs. The reference differences consecutive rounded-down endpoints and encodes every group length separately. Tests cross base-128 digit boundaries and long carry chains. Tripling both rows and groups must triple the byte sequence. The sum of endpoints becomes three times the old sum plus three times the original row count times the original group count.

## Where the saving disappears

Use 8,193 ticks, base 8,193, increment 2,048, starting phase 1,024, six lanes, initial lane five and first frame 123. The 2,048 selected tick indices are

```
3 + 4*j + (1 if j >= 1024 else 0)
```

This follows by locating the first tick where the cumulative numerator reaches each multiple of the base. There is exactly one gap of five among gaps of four. After a single contraction the implementation has 2,048 gaps with one long choice. It assembles the full word in the one-choice case. The packed lane operation then converts two 8,193-byte strings to integers and the result back to bytes. The joint period offers no reduction on this window.

The table counts the width of each packed operand using the reviewed window builder and the joint period rule. The other columns count the separate experimental check in `audit.py`. A probe evaluates one proposed block length. A template tick evaluates one accumulator step in Python. These units have different costs.

| Schedule | Output bytes | Packed width | Probes | Template ticks | Complete proof |
| --- | ---: | ---: | ---: | ---: | --- |
| Regular, base and length 8,192 | 8,192 | 12 | 2 | 20 | Yes |
| One delayed gap | 8,193 | 8,193 | 10 | 45 | Yes |
| Increment 4,181 and base 6,765 | 2,048 | 2,048 | 12 | 220 | No |

## Test a short block for more than one use

The demonstration considers lengths P divisible by the lane count and at most the smaller of 64 and one quarter of the request. It picks the smallest absolute phase drift, writing P times the increment as a multiple of the base plus a signed remainder d. The lane is identical at the start of every full block.

Build one block and record the smallest and largest phase among all prefixes, including both endpoints. In copy t, the numerator at each prefix differs from the original by a fixed whole number of bases plus t times d. If adding t times d leaves every original residue in the interval from zero to base minus one, all prefix quotients change by the same integer. Their successive differences, hence every selection and lane label, remain identical.

For positive d the largest safe copy index is the remaining headroom above the maximum divided by d, rounded down. For negative d use the minimum divided by the magnitude of d. Zero drift allows all remaining copies. Recompute at the first uncertified block. A block of length P selecting c ticks adds P times c to its index sum on each successive copy, so an arithmetic series gives the total.

The delayed-gap example uses 341 copies of a 12-byte block, one transition block, 340 copies of a new block and a nine-byte tail. This accounts for all 8,193 bytes. The construction avoids packing full-length integers. It still allocates and copies the output, and the final join can hold expanded pieces alongside the answer.

## Limits and adoption

The check stops after four templates and defers expansion until the whole request is covered. Of the 4,493 frame calls it verified 1,079 complete constructions, abandoned 610 attempts and found no eligible length for 2,804. These counts reflect the chosen test distribution. On the irregular example it spends 220 tick evaluations before needing a fallback. The regular example already has a cheap joint period. A practical next step is to bypass exact periods and reject large drift before building templates. Such a filter affects how often the check runs and must leave unproved jobs to a complete solver.

The same test could build routing bytes for interleaved print heads when a constant feed ratio is close to a short repeating pattern. It requires deterministic output from the carry and a repeating channel assignment. Changing increments, per-tick effects or additional state would need separate proofs. No elapsed-time advantage follows from the work counts.
