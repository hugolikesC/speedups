# When a byte column is worth packing

On the supplied switch updates for seeds 1 and 2, 164 of 192 banks came
back unchanged. Testing equality first lets the competitor reuse one immutable
zero result per length within a call. The submitted `optimized` method packs
every bank at least 32 bytes wide. The competitor packs every changed bank,
including short ones.

| Switch inputs across both sets | Packed banks, optimized | Packed banks, competitor | Packed positions, optimized | Packed positions, competitor |
| --- | ---: | ---: | ---: | ---: |
| Supplied updates | 100 | 28 | 4,736 | 776 |
| Final bit changed in every bank | 100 | 192 | 4,736 | 6,192 |

The second test keeps each original bank and flips only its last bit.
No pair compares equal, and a long shared prefix can raise comparison costs.
Each packed position accounts for two input bytes and one output byte. These
counts omit comparison costs, dictionary lookups and work on unpacked banks.
They establish no elapsed-time advantage. The strongest control for repeated
updates is `strong`, which already skips equal banks at every length and
uses `map` on changes.

## What transfers

* **Tiered charges.** Build a lookup from its increases. An increase at
  index `k` contributes its value times `(256**256 - 256**k) // 255`, whose
  bytes are one from index `k` onward. Combining the increases before division
  builds the whole staircase with one packed division. Both table construction
  and packed addition rely on nonnegative totals bounded by 255.
* **Calendars.** Shift each packed calendar once to form adjacent pairs
  before counting votes. Only bit seven of each byte can see another day.
  Clearing those bits in the required room mask protects the entire result
  and eliminates four table translations at the cost of extra integer work.
* **Stencils.** Uniform choices can return an input. One intervening run
  takes slices. Busy masks still use packed selection, where `optimized`
  already performs much the same work.

These techniques assume ready-made byte columns. Gathering rows, allocating
temporaries and moving large integers can outweigh the saved work.

Run `python3 -B check.py PATH_TO_TRIAL.py` with Python 3.10 or later. It
checks all four methods against a scalar specification, including exact
types, order and retained answers.
