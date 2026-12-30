# Why winning most sorting jobs still took more time

Buckets finished the 72 reserved jobs faster in total than DC, the portable sorting method we selected. At 4,096 rows per job, DC took 9.1% more time on CPython 3.13.18 and 7.4% more on 3.15.3. DC won 43 and 48 of their individual races. One conference schedule accounted for 56% and 70% of the total time gap.

## Which bookings can we ignore?

In [job Z](cases/confirmation/Z.py), an organiser needs the first 409 talks from a list of 4,096. Put rooms in alphabetical order. Within each room, put talks with higher demand first. Keep the original order when both fields tie. Each booking record holds three counts in JSON. To measure demand, read the confirmed seats and the waiting list and add them together. Online viewers take no seats.

Each of eight rooms has 512 talks. Room A101 alone fills all 409 places. Buckets groups the talks by room and reads the 512 booking records for A101. Any one of those talks could make the cut, including the final one in the room. The 3,584 talks in the other rooms can wait.

[DC](entries/DC/README.md) has a shortcut for requests of at most 64 places covering at most a quarter of the input. It keeps a moving list of rooms that could still supply an answer. As more talks arrive, the last room on the list can lose places until the entire room drops out. DC keeps all contenders in a room that still has even one place.

A request for 409 talks exceeds that limit. DC sorts every talk by demand, then stably sorts by room. That reads all 4,096 booking records. On 3.13, DC took 4.067 ms against 0.648 ms for Buckets. On 3.15, it took 4.339 ms against 0.708 ms. This was its largest loss to Buckets on both builds. In the smaller version, a request for six talks out of 64 let both methods read just eight records.

## What the totals measure

The [plan](PLAN.md) split 99 synthetic applications into 27 for development and 72 for confirmation. Each used the same seed at both sizes. Four shuffled rounds per development job and size on each build led to the [choice of DC](choice.json) from 15 entries. We ranked entries by the geometric mean of their four total times relative to Pairs, which sorts on both fields together. We kept one method for every reserved job.

Three other controls tested different ways to get the same answer. Passes sorts twice, as DC does for larger requests. Heap keeps a short list of promising entries when only part of the output is needed. Runs sorts row positions by the first field and resolves ties in the groups that reach the answer.

The [results](RESULTS.md) sum each job’s median over 12 rounds. Each method occupied each position twice. Smaller totals mean less time. All times are in milliseconds.

| Method at 4,096 rows | Python 3.13 | Python 3.15 |
| --- | --- | --- |
| Pairs | 129.673 | 129.682 |
| DC | 73.414 | 75.659 |
| Buckets | 67.291 | 70.459 |
| Best of five controls per job, chosen afterward | 62.044 | 64.460 |

DC cleared the 1.20× target against Pairs with ratios of 1.77× and 1.71×. It missed the main 1.10× target against the fastest fixed control, Buckets. At 64 rows, Buckets took 0.974 and 1.015 ms across the 72 jobs. DC took 1.007 and 1.034 ms.

Across a run of all 72 larger jobs, Pairs requested 294,912 second keys, DC requested 215,792 and Buckets requested 153,090. Each key must be safe to skip. A callback that records a sale or must report malformed data would change the meaning of the result.

## What a caller pays

Both builds ran on one Apple Silicon Mac. The input tuple was already in memory. Each measurement included one call, its temporary data and the final tuple of original objects. Input generation, startup, imports, checks and disposal of the answer were separate. No earlier answers carried over. The interpreter and hardware could warm up. Every output was checked for object identity and order. The [compiled follow-up](../native-ties/SUMMARY.md) compares two more ways to handle ties on these same jobs.
