# A moving warning can defeat both replay and suffix filtering

A status panel prints one fixed-width field per station. Every field says
`DONE` except one that says `WARN`. The first rule rejects any report
containing `WARN`. The other rules look for phrases such as
`station 7 DONE`. These may occur in narrative reports but are absent from
the panel. The rule that decides every panel is constant. Its location moves.

This separates two kinds of locality. A program can predict which rule will
fail even when it cannot predict where the evidence will appear. Storing
the literal and its endpoint as a single witness makes these two predictions
succeed or fail together.

## Two orders of exactly the same reports

For k fields the audit constructs k distinct lines and visits each line
2(k−1) times. One order rotates through the fields. The other follows two
laps of an Euler circuit through the ordered pairs of distinct fields.
Within a lap, each transition occurs exactly once. Both streams start at
the first field. They have equal line lengths and the same multiset of rows.

The period of the transitions in the second order is k(k−1). Choose the
rule count n so this exceeds the learning window of 2n+6 rows. No window
can contain a repeated pair of witnesses, even if it straddles the lap
boundary. Plain blocks and failed discovery therefore use the same fallback
throughout. In the rotation the first pair repeats at row k+2 and every
subsequent replay hint succeeds.

On a fallback the previous endpoint now holds `DONE`. On the initial row
the uninitialized endpoint selects the last field, also `DONE`. All n−1
distractors share that suffix. Each triggers an anchored comparison before
the first group finds `WARN`. The comparison cannot succeed because the
panel contains no station names. The varying order thus requires m(n−1)
anchored comparisons for m reports. Direct needs only m membership checks.
This gap persists even with just k distinct input strings.

## Counted work

The audit checks the ordinary strings first. A second pass uses a string
subclass that counts calls and delegates to the original operations.
The two rightmost columns count all calls to `endswith` by the pair replay
implementation, including discovery, successful probes and fallback.

| Rules | Fields | Reports per order | Rotation | Varied order |
| ---: | ---: | ---: | ---: | ---: |
| 16 | 8 | 112 | 252 | 1,680 |
| 64 | 14 | 364 | 1,356 | 22,932 |
| 256 | 24 | 1,104 | 7,708 | 281,520 |

For 256 rules the rotation also required 26 membership checks, 26
rightmost searches and 26 endpoint slices. Each of these counts rose
to 1,104 in the varied order. Direct and the last-literal control each
used 1,104 membership checks and zero anchored comparisons in either
order. A membership check can search much more text than an anchored
comparison. The counts exclude building both rule indexes, dictionary
lookups and loop overhead. They cannot establish a runtime ratio.

## A possible change

Keep the identity of the last rejecting rule separately from its location.
When an endpoint has a crowded suffix bucket, try the last literal on the
whole current line before enumerating candidates. A successful search is a
sufficient rejection. Its new position can refresh the endpoint. On failure
continue with the usual checks. This also applies to scanning repeating
diagnostic codes in variable-width event summaries.

The separate `last_literal` control demonstrates the rule-only part. It
tries the last literal first and scans the remaining rules on a miss.
A failed search proves the same literal can be skipped during fallback.
An empty literal still rejects every report. An unpredictable
rule on a long report can add a full scan before an easy early rejection.
An implementation combining both strategies should preserve a cheap
verified endpoint hit and limit speculative searches. The audit does not
measure that combined design.

## Correctness checks

Run `python3 -B audit.py TRIAL_PATH IMPROVED_PATH` with Python 3.10 or
newer. A scalar reference checks each ordered tuple and the exact type of
each Boolean. All 4,096 length-six sequences of the four possible failure
sets for two checks are realized separately as reports, half-planes and
reservation masks. Longer streams change phase, reorder rules, reverse
rows or interrupt a cycle with clean rows. Additional cases cover empty
inputs, duplicate and empty phrases, zero normals, strict boundaries and
large integer values.

Direct and replay agreed with the reference on 12,326 jobs and 79,688
rows each. The last-literal control passed all 4,117 text jobs. The audit
rechecked 28,787 retained replies after all calls, including 18 instrumented
runs. These checks cover the constructed families and leave other input
distributions open.
