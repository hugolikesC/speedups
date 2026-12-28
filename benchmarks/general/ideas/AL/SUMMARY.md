# Budgeting lower-bound checks when the best choice can change

A label corrector ranks words by unit edit distance and breaks ties by list position. For the query “cart”, it tries the previous winner “cat” at index 5 and finds a distance of one. It can skip “carpet” because the length difference alone requires at least two edits. The entry “carts” at index 2 could tie and win. The corrector scores it, confirms that one insertion suffices and updates the leader.

## When a check can replace a score

The caller needs the minimum integer score and its earliest index. An empty list has no winner. Each request runs to completion before the next. Scores and bounds must be stable within a request, defined for every candidate and free of side effects. A lower bound must never exceed the true score. One overestimate can hide the winner.

The selector scores the previous winning index afresh. It starts at zero if there is no valid hint. It then scans the ranges on either side. A probe compares a candidate’s lower bound with the best score so far. A larger bound rules out the candidate. An equal bound rules it out only if its index comes later. Every other candidate gets a full score. This preserves the result even when the entire list changes.

## Limiting wasted probes

A balance starts at eight. Each exclusion adds one credit up to eight. A probe that fails to exclude spends one credit. Failure at zero sends the next 15 candidates straight to full scoring. This countdown continues across requests and ignores the initial score of each request. The selector needs constant space and no training pass. It reads and updates one winner index per nonempty request and adjusts the balance once per probe or contiguous run of direct scoring.

In any interval let E count candidates excluding each request’s initial choice, P count probes and S count skipped scores. The guarantee is 16P ≤ E + 30S + 135. To see why, value each credit at 15 and each remaining countdown step at minus one. A failed probe drops this value by 15. An exclusion adds at most 15 and a direct step adds one. Since P − S probes fail and E − P steps are direct, the net change is at most E + 30S − 16P. The value stays between −15 and 120, so it can drop by at most 135.

## What the demonstration counted

In `experiment.py`, each application handled 36 requests of 32 choices each. A direct scan computed 1,152 scores. Two groups of related requests surrounded 12 unrelated requests. All selectors returned the same ordered answers.

For patch matching, one squared pixel difference bounds the sum over 32 pixels. The budgeted selector computed 491 full scores and made 711 probes. For label correction it computed 732 distances and made 666 probes. For pipelines with 32 successive stages of positive duration, the initial ready time bounds the final completion time. The selector computed 698 completion times and made 726 probes.

Each unrelated phase required all 384 scores under the tested policies. The selector made 31 probes out of 372 opportunities, the maximum the bound permits when none succeed. Across the full patch stream, always probing after scoring the previous winner took 1,116 probes and 471 full scores. Budgeting saved 405 probes at the cost of 20 extra scores. The saved probes must cover those extra scores and the bookkeeping to break even. Periodic failures can also line up with every retry and leave useful bounds untested.

## Applying exclusions to many positions

The programs in `trial.py` intersect shifted bit masks to reject whole sets of positions. They find the first wildcard pattern match in a log, select the first catalog item meeting all minimum ratings and count places where a footprint fits on a floor plan. The adverse catalog uses broad thresholds that rarely repeat. Building a mask reads a whole column even when a direct scan could stop near the front. A recent early match triggers a check of the next query’s first eight positions before building more masks.
