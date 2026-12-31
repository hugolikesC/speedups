# Pool renewals with a capped family fee

Count the early and regular days separately and multiply their ticket revenue by the family size. The deadline itself carries no late fee. The first late invoice is due the following day, and each fee applies once per family.

Write h for half the increment in cents. Late day d is below the cap precisely when d(d + 1) is at most B, the integer quotient of cap minus one by h. If s is the integer square root of B, then s(s − 1) ≤ B and (s + 1)² > B. One comparison distinguishes s from s − 1.

For k uncapped late days, the fees sum to h k(k + 1)(k + 2)/3. All remaining days pay the cap. The formula uses fixed work under this price schedule.

Run `python3 -IBS -bb check.py path/to/workload.py` for direct comparisons and an independent ledger of daily increments.
