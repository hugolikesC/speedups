# Recovering the phase of a sequence of short-circuit checks

Suppose a batch alternates a common failing check with different specialist checks. Its first failures might read `0 1 0 2 0 3 0 4`, then repeat. Check 0 alone gives little information about what comes next. Its recurrence every two rows can also make a period estimator choose 2. The pair `0 3` identifies a particular place in the eight-row sequence.

This method uses adjacent pairs to discover a cycle and to recover its position when rows arrive out of step. It stores **which check to try**. Every rejection still requires a failed check on the current row. It works for pure, total predicates when the only result is whether every check passed. Callers that need the first failure in a particular order or any side effects must keep those semantics.

## How replay works

The successor predictor records the last check that followed each failure. The competing period voter records gaps between individual failures in a bounded prefix. Here a scan records the witness for each rejection and a blank for each acceptance. When an ordered pair of consecutive witnesses recurs, the entries after the first pair through the second pair form a proposed cycle. Its first entry is the next guess. This also allows a period longer than the rule count.

* A successful guess rejects immediately and advances one slot. An unsuccessful guess triggers a complete decision with the ordinary checks or a sufficient acceptance test. Blanks cannot reject.
* On two nearby misses the algorithm looks up the latest adjacent pair in the cycle. If one guess succeeded between misses, that verified witness forms the first half of the pair. A match moves the phase to the end of that pair, so future guesses resume at its successor. The index includes the pair across the wrap. It is built only when needed.
* An observed witness fills a blank immediately. Replacing a nonblank slot requires the same correction one lap apart. Only the two neighboring index entries need updating. A repeated pair may be ambiguous or lose an index entry during replacement. Prediction quality can suffer without affecting answers.
* Five misses in eight rows without realignment abandon replay. Discovery samples up to twice the rule count plus six rows. It stops early once four or more acceptances account for at least a quarter of the sample. After an unsuccessful search or a short failed replay, plain scanning continues in blocks of the rule count plus eight. A block with fewer than a quarter accepted prompts fresh discovery. These thresholds are heuristics.

A build scheduler could apply this to checking independent resource limits while rotating build configurations. Several configurations might exhaust memory, each followed by a different queue exceeding its job quota. When one configuration is skipped, a later pair of observed failures can restore the expected rotation.

## Exactness and application details

Each stored witness comes from a real rule. Check order and the location of the first observed failure may change. In every path a rejected row has at least one violation. For an accepted row the following arguments exclude all violations. Processing one row at a time and appending its Boolean gives the same ordered tuple as direct evaluation by induction. All state belongs to that call.

* **Calendars.** The witness specifies the station and its occupied mask. A nonzero intersection with the current request proves a conflict. Otherwise a fallback checks stations until a conflict or exhaustion. During initial discovery newly observed blockers move to the back, giving unseen stations a chance in rotations. The first eighth stay fixed. Normal order returns after three repeat observations or on entry to replay. This preserves a permutation and limits discovery to at most eight times the direct intersection count on any row. A direct blocker in the protected prefix stays in place. Any other direct decision already costs at least the integer part of one eighth of the rule count plus one. Plain blocks use the period voter's short-circuit mask scan.
* **Clipping.** A guessed plane must violate the exact integer inequality. The fallback retains the period voter's Cauchy–Schwarz test. With nonnegative bounds, a point of squared length at most every `floor(c² / (a² + b²))` for nonzero normals satisfies every plane. Zero normals then impose no restriction. A negative bound disables the disk shortcut. All remaining points get an exact scan.
* **Reports.** A guess contains a literal phrase and an endpoint relative to the report end. One full suffix comparison verifies that guess. The fallback extends the competing endpoint method by indexing phrases by up to four final characters at the last located endpoint. Every bucket candidate still needs a full comparison. If this fails, the competing first-word grouping permits skipping only phrases whose required prefix is absent. The remaining groups get literal substring searches. Empty phrases reject every report.

## A family with a work bound

Take n rules, n at least 32, with exactly one failure per row. Repeat the sequence of pairs `(0, 1), (0, 2), …, (0, n-1)`. Start with three laps. Then repeat a lap missing the first pair followed by a full lap, for q deletions in all. Write m for the total rows. Calendar rows can request the single occupied bit at just the failing station. For clipping, point `(i, i²-1)` exceeds plane `(2j, -1, j²)` by `1-(i-j)²`, strictly positive exactly when i equals j. The disk cannot accept these points.

All adjacent pairs in a lap are distinct. Discovery therefore takes one lap plus two rows. The first four station indices are protected until the third repeat of 0 ends demotion. The scan costs above one check per row sum to `n(n-1)/2 + 1`. After each deletion the first 0 still matches. The wrong specialist guesses trigger scans through indices 2 and 3, costing three and four additional tests. The intervening 0 was verified, so the pair `(0, 3)` restores alignment. No slot is replaced. Total station intersections or plane tests equal

`m + n(n-1)/2 + 1 + 7q`.

The competing voter receives four gap-two votes from 0 and selects period two. Every subsequent specialist differs from the previous specialist, forcing a scan on each such row. It uses order m times n tests on this family. The replay bound is linear in m after quadratic discovery. This advantage depends on the sequence of violations. The inputs are already accessible by index, so the bound excludes creating or transmitting dense rows.

## Checked work and limits

Run `check.py` with the original module and competing module as its two arguments. All five methods matched independent definitions on 772 jobs and 13,490 row answers per method, including 729 short exhaustive streams. A separate run wraps individual operations to count work. The columns below compare the period voter and pair replay on complete streams, including discovery and fallback.

| Stream | Rows | Counted operations | Period voter | Pair replay |
| --- | ---: | --- | ---: | ---: |
| Reports, seed 1 | 540 | Searches / anchored alternatives / slices | 127 / 11545 / 0 | 127 / 1066 / 124 |
| Reports, seed 2 | 540 | Searches / anchored alternatives / slices | 148 / 11343 / 0 | 148 / 1270 / 194 |
| Clipping, seed 1 | 400 | Plane tests / norm setups / disk tests | 862 / 40 / 14 | 789 / 40 / 36 |
| Clipping, seed 2 | 400 | Plane tests / norm setups / disk tests | 929 / 40 / 17 | 852 / 40 / 39 |
| Scheduled, seed 1 | 396 | Intersections | 1766 | 1585 |
| Scheduled, seed 2 | 396 | Intersections | 1560 | 1293 |
| Unscheduled, seed 1 | 396 | Intersections | 9154 | 9154 |
| Unscheduled, seed 2 | 396 | Intersections | 8930 | 8927 |

With 33 rules and five deletions the constructed family has 822 rows. Both numerical versions used 1386 tests against 8088 for the voter and 7675 for the successor predictor. The clipping version also performed 33 norm setups and 76 disk tests. The equivalent text sequence used two searches, 831 anchored alternatives and 76 slices against two searches and 7713 alternatives for the competing endpoint method.

An anchored alternative counts one phrase considered, even inside a single native tuple comparison. Python dispatch, hashing, list moves and differences in search length can outweigh saved checks. The unscheduled counts leave little room to pay for learning. A 150-row stream with cheap early blockers took 1170 intersections against 1110 for direct and the voter. A late cycle took 2054 against 1837 for the successor predictor. With 80 changing text endpoints, replay used 158 substring searches against 80 for direct.

Storage is linear in rule count plus indexed phrase text and output. Numeric discovery or fallback can scan all n checks, and a wrong guess can repeat one check. Initial station moves can shift a quadratic number of references in total. Building the pair index costs one pass over the cycle. Dictionary operations have expected constant cost for bounded keys. Large integers, long phrases and collisions can increase that cost. Clearing pending corrections on realignment costs at most the work of collecting them. Text fallback can still search every phrase and test every member of a crowded suffix bucket. There is no general speed guarantee or successor-style credit bound.
