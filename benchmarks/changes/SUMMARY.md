# Can a program learn which results an edit invalidates?

A dashboard has a hundred panels. Most of them show the same answer after one edit. The difficulty is knowing which ones can skip their calculations. A panel may read a local price, use a default when that price is absent and switch to a different supplier when stock runs out. A developer could list every possible dependency in advance. This experiment lets the program discover the ones that matter during the calculation itself.

## The exact shortcut

Each request reads every changing value through a supplied function. Record the names it reads, including unsuccessful lookups. Save the answer and register the request under each name. When a value changes, retire every saved answer registered there. Recompute only when a retired request is needed again. Register the new reads even when the new answer looks identical.

This is safe for a deterministic read-only calculation with a complete edit log. If the first read still returns the same value, the next choice must be the same. The argument repeats until the computation finishes. An edit outside those reads cannot affect the answer. A hidden clock, a mutable global or an omitted edit breaks that reasoning. The program also pays for maintaining all those links.

## What happened

We [locked eight implementations](README.md) before opening twelve streams from six contributors. The primary method used the reverse index above. Our three simpler alternatives were recomputing every answer, clearing all cached answers after any effective change and checking a request's previous reads when it returned. The [plan](PLAN.md) fixed the main comparison against recomputation on CPython 3.15.3. Two seeds gave 24 observations. Each time was the median of sixteen full streams starting cold.

The index cut 84,946 evaluations to 37,207. It still took 82.46 ms against 61.13 ms for recomputation, summing one median per observation. It won eight comparisons and lost sixteen. The geometric mean of direct time divided by indexed time was 0.9103. A score above one would favor the index. The same score stayed below one on Python 3.10 and 3.13.

Two [telemetry displays](G/README.md) show why. On the first seed the service monitor recalculated a percentile from each packet. Only a few changed at once. The index needed 192 evaluations for 1,368 requests and cut 3.71 ms to 0.82 ms. A queue display did cheap arithmetic on rapidly changing counters. It needed 2,722 evaluations for 2,880 requests and raised 1.76 ms to 5.11 ms.

## Calls versus elapsed time

A [history trie](trie/README.md) remembers every distinct path through a request's reads. It can reuse answers when a previous state returns. In the stated black-box model it achieves the minimum number of evaluations. It needed only 33,679 here, yet took 127.06 ms. An extra [space test](space/README.md) shows why keeping everything can also become costly in memory.

The secondary method [E](E/README.md) took 45.24 ms. A [new test](check_dashboard.py) later showed it can return an obsolete answer. One tile changes from missing to 5. A detail view sees 5 but the next full panel still reports it missing. E failed the contract. The timing remains for audit. The [next study](retest/PLAN.md) had already chosen E for confirmation and specified no substitute if it failed. Both seeds passed the original answer checks. Passing real examples alone missed the faulty sequence of edits.

Two [editor views](N/README.md) across 37 Git revisions reversed the ranking. Checking previous reads won every comparison against the other simple controls on CPython 3.15 and took 8.98 ms overall. Recomputing took 24.95 ms, the index 10.10 ms and E 13.00 ms.

The [full tables](RESULTS.md) give every stream and link the timing rounds. The [separate audit](Q/README.md) checks orders, call counts and scores. The lessons depend on the cost of the callbacks, how many requests return and how widely edits spread across their inputs.
