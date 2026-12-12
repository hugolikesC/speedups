# How much can a cost check miss?

This follow-up tests the frozen [T policy](../confirmation/T/candidate.py) after seeing its code. T looks for costly dictionary work, suspicious hashes and changes in input size. On the [original 17 stresses](README.md), its largest median slowdown relative to the faster direct loop was 1.30×. On a new batch with 384 distinct byte records it took **139 times as long as direct**.

## Measured examples

These are medians in milliseconds from a single run on CPython 3.13.18 on an arm64 Mac. Direct takes the lower median of the comprehension and list of mapped results. [Bulk](../confirmation/R/controls.py) always uses a dictionary. Calls is the median number of real callback evaluations by T.

| Case | Direct | Bulk | T | E | F | Calls |
|---|---:|---:|---:|---:|---:|---:|
| by_field | 5.831 | 0.614 | 0.653 | 0.626 | 0.285 | 16 |
| isolated_third | 0.083 | 20.754 | 0.094 | 20.856 | 5.921 | 1,552 |
| runs_collide | 0.183 | 63.052 | 0.208 | 1.257 | 9.829 | 4,624 |
| valid_period | 4.949 | 4.050 | 4.065 | 4.071 | 0.633 | 8 |
| valid_first | 0.026 | 3.580 | 3.605 | 3.588 | 0.178 | 384 |
| valid_last | 0.026 | 3.574 | 0.027 | 0.027 | 0.027 | 384 |
| hidden_width | 0.056 | 3.513 | 3.491 | 3.497 | 3.501 | 95 |
| visible_width | 0.055 | 3.495 | 0.047 | 3.494 | 3.504 | 97 |

The five new cases use a validation byte. A valid record requires a SHA-256 digest of its bytes. An invalid one returns `None` after checking the first byte. In the friendly case eight valid records repeat in sequence, each in fresh storage. T evaluates only eight of 384 positions, though hashing and comparing the keys still costs time.

**Same size, different work.** Put a single valid record first among 384 distinct 32 KiB records. Its digest makes the first call expensive. Dictionary hashing can then look affordable against that initial cost, even when the remaining 383 calls are cheap rejects. T made all 384 calls in every timed trial. Reversing the list put a cheap call first and nearly eliminated the overhead. Both orders contain exactly the same records.

**A missed transition.** Start with 25 copies of a valid 4 KiB record. In the final 96 positions, put two more copies at zero-based positions 73 and 120, and 94 distinct invalid 128 KiB records elsewhere. On the route that starts with one call and a 24-item section, the next size checks inspect just those two short records. An expensive final section can finish before T reacts. Swapping each short record with its predecessor reveals the larger size. The two orders have identical multisets. Each had one of 12 trials where T ran all 121 calls, so its decisions can vary.

## Reproduce

From the map-stress directory run

```sh
python3 -B followup.py --report followup.json
PYTHONHASHSEED=280173 python3 -B followup.py --check-only
PYTHONHASHSEED=280173 python3 -B followup.py --json > local-followup.json
```

The [script](followup.py) verifies the T source digest. It checks both matched pairs, runs the [247-batch contract audit](../universal/S/README.md) on T and independently observes T's calls on all 22 cases. Each method receives fresh input, two warmups and 12 balanced samples. Timing includes setup, key work, callbacks and output creation. All timed outputs are checked against direct results outside the timer. [Raw data](followup.json) include both direct controls, method order, times and callback counts. The targeted cases establish possible losses, with no estimate of their prevalence.
