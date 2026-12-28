# When can the first frame pay for itself?

A job arrives with no saved plan, no earlier input and no spare examples for tuning. Its first answer is due soon. A method can inspect the request and choose how to run it, but every decision uses part of the time it hopes to save. We gave 99 proposed methods the same problem and kept the direct calculation in the race. The most useful result was a distinction between seeing a single frame and seeing the whole schedule of changes.

## The result on one frame

The [development screen](DEVELOPMENT.md) used 24 applications. The first choice, [CL](entries/CL/README.md), then faced 75 other applications from the same three families. On 225 ordinary one-frame jobs, the direct loop took 20.79 ms in total on CPython 3.13.18. CL took 18.53 ms. On 3.15.3 those totals were 20.39 and 18.20 ms. That is about 11% less elapsed time on each build. CL won only 103 of 225 individual calls on each. Several larger savings outweighed a greater number of smaller losses.

Changing the traffic changed the result. On the adverse single frames, the candidate took 22.06 ms against 21.68 ms on 3.13, and 21.59 against 21.50 ms on 3.15. The method still had to decide whether reuse could help. There was less work it could omit. A developer replacing a fast single call needs to know how often this happens and how much each miss costs.

## How one deadline can replace repeated checks

Consider a calculation that reads a selector and follows it to a price. On the first calculation, CL can see which fields it read. Since the entire request supplies the schedule of replacements, it can also see when any one of those fields first takes a different value. The earliest such change is the deadline for reusing that result. A change to an unrelated field can pass without another calculation.

Until the deadline, the same input produces the same first read. Its value is unchanged, so a deterministic function takes the same next step. The reasoning continues to the answer. At the deadline the next request must compute again. It may then follow a different branch and discover a different set of fields. This argument needs accurate reports of changes, pure callbacks and access to the schedule in advance. A live feed may supply no such schedule.

On separate complete ordinary jobs, CL ran at 1.91× and 2.01× the speed of direct evaluation. The adverse totals went the other way, with direct time divided by CL time at 0.885 and 0.904. More frames can offer more opportunities to reuse answers or more changes to track. Job length alone tells a caller little about the payoff.

## What the comparison establishes

All 99 methods passed the screen on both Python builds. The [plan](PLAN.md) fixed the split, eligibility checks and selection before the timings. It ranked candidates by how well they held up on the weaker of their two development results. Six advanced. CL stayed the primary choice throughout confirmation. The [results](RESULTS.md) keep all six and show individual losses. Over 900 confirmation jobs, the direct loop took 1.20 and 1.24 times as long as CL. Picking the fastest of three generic controls after each measurement beat CL in total. Handwritten specialists ran much faster again.

These timings start at the method call inside a running interpreter. They include the method's setup and the complete ordered answer. They exclude imports, preparing the supplied input and checking the result. Every call had to agree with a separate direct evaluator, including stable ranking and repeated positions. Both interpreters ran on one shared arm64 Mac. The application families were known from earlier work. The [replay instructions](README.md) let a reader check answers and selection independently of the physical timings. CL remains an experiment. Before adopting this approach, try an input where the selector changes often, another where it stays fixed, and a third with almost no repeated keys. Keep the losses in all three comparisons.
