# One passing row can prevent every shared hit

An interleaved filter tries recent failures from the same source, then alternates ordinary rules with likely failures from other sources. The shared list learns from searches that reach the rest of the ordinary scan. It admits a late rule on its second discovery in a block of 2B such searches, where B is the bit length of the number of rules.

The all-rejection case has a useful guarantee for B recurring late failures. That guarantee is sensitive to a small change in the traffic. A periodic stream with just one pass per 2B rows can keep every shared prediction wrong indefinitely, even with exactly B recurring failures.

## Constructing the failure pattern

Give each row a fresh source. Cycle through the last B rules in order, violating exactly one per rejected row. After every 2B − 1 rejections insert one compliant row. Resume the cycle where it stopped.

In each block the first B rejections visit all B rules. The next B − 1 rejections promote all but the last of those rules. None has a third appearance within the block. The pass completes the block. The first rejection of the next block is the one missing from the shared list. Its ordinary search clears the previous evidence and begins the same pattern with the cycle shifted. One isolated pass also leaves demand prediction active.

Thus the ordinary scan still examines almost the entire rule set on each row. With k rules this takes order nk tests over n rows, even as the fraction of passes falls toward zero for increasing k. The stated guarantee assumes a rejection on every row. The periodic passes break that assumption.

The test uses distinct bracketed phrases, single-column overloads and integer half-planes. For point rule i starting at zero, use coefficients (3i², −1, 2i³ − 1). Point (j, j³) violates rule i exactly when (j − i)²(j + 2i) < 1. For nonnegative integers this holds only at i = j. Taking j = k passes all k rules.

## Counting the work

The table counts plane tests for 216 rows and 63 planes, so B is six. For a separate counting run, an integer subclass records multiplication of the second coefficient and returns the ordinary integer product. A negative offset at the first plane disables disk construction before any multiplication. All checks also run on plain integers. The counts exclude table operations, allocations, expiry and output costs.

| Point stream | Direct | Submitted | Rolling control |
|---|---:|---:|---:|
| Six late failures in rotation | 13,068 | 2,169 | 1,149 |
| Same rotation with one pass every twelve rows | 13,113 | 13,468 | 2,354 |
| Seven late failures, each with its own recurring source | 12,957 | 629 | 14,190 |

In the middle row the shared list adds 15 speculative tests in the first block and 20 in each of the next 17. Every ordinary test remains necessary under this policy.

## A stale expensive rule

The opposite problem occurs when the list stops aging. Four initial rows promote rules three and four. The next 256 fresh sources each pass rule one, pass the shared prediction of rule three and fail ordinary rule two. The loop exits before the second prediction and never updates the block.

Rule three multiplies an 8,192-bit coefficient. Direct evaluation performs that multiplication four times, the submitted method 262 times and the rolling control ten times. Their total plane counts are 526, 784 and 534. A bound on extra rule tests alone gives little information about arithmetic work when their costs vary.

## A possible change

The rolling control ages each failure separately. It remembers late rejecting positions from the last 2B rows. A second sighting admits a position. Every actual rejection refreshes its position if late enough, including a successful prediction. The list retains at most B entries and evicts the least recently refreshed first. A queue of at most 2B + 1 sightings expires unused entries even when ordinary checks end early.

In the interrupted rotation each late rule returns within B + 1 rows. All survive after training. In the expensive case a rule that stops rejecting expires after at most 2B more rows. This suggests replacing just the shared admission policy while retaining local witnesses. The control isolates the rolling policy and omits the local tables and disk. The third table row shows why dropping local prediction can be costly. Extra maintenance on every row also needs evaluation.

The same issue can occur in production inspection when a line rotates through recurring defects and inserts a conforming calibration unit at fixed intervals. Retesting learned checks is safe only for pure predicates with a Boolean result. Reporting the first defect would require additional ordering guarantees.

## What was checked

Run `audit.py` with the original and improved modules as its two arguments, in that order. A full independent scan, the original direct method, the submission and the rolling control agreed on 3,897 jobs and 68,346 rows per method. All 11,691 returned tuples from the three tested methods were checked again after subsequent jobs for exact Boolean types and order.

The suite enumerates five changing decisions over four outcomes in each application and every ordered pair of planes with coefficients from −1 through 1 on a 25-point lattice. It also covers empty and singleton inputs, large integer tangencies, overlapping and empty phrases, signed capacities, source changes, phase changes and the three distributions at four rule counts. The evidence concerns correctness and counted operations on these inputs. It establishes no elapsed-time comparison.
