# Shared print quotas

A copy room reconciles the closing sheet allowance for each workgroup
from its opening balance and chronological print requests. The service
can release part of a job. Any unserved sheets require a new request.
Only final balances are needed, in the original order of the accounts.

Balances range from 0 through 200 sheets. Event 0 grants 50 sheets up to
the cap. Codes 1 through 32 request that many sheets, consuming at most
the available balance. No individual event resets the account. For
example, an opening balance of 190 and events 0, 32, 6, 0, 14 produce
successive balances of 200, 168, 162, 200 and 186.

## Synthetic accounts

`cases(seed)` supplies the transition table and 96 separate histories.
Opening balances include 0, 1, 2, 198, 199 and 200, plus one from each
of 90 bands across the interior. The account order is shuffled.

Each account covers 10 to 12 five-day weeks. Weekly demand varies around
an account-specific volume. A deadline day has extra traffic and some
weeks include a day with no printing. The automatic grant still arrives
on those days. Small requests of 1 to 4 sheets, medium requests of 5 to
12 sheets and larger requests of 13 to 32 sheets occur with probabilities
of 70, 25 and 5 percent respectively.

## Manual reconciliation

`special` reads the cap and grant from the supplied table and uses the
meaning of the request codes. It scans backward, keeping the effect of
the processed suffix as an integer shift clipped between two endpoints.
The endpoints are the suffix results for incoming balances 0 and 200.
Initially the shift is zero and the full range is possible.

A reverse byte search finds the previous grant. All consecutive requests
after it can be combined by summing their sizes, since each can only
reduce the balance. Subtracting this sum from the shift can lower the
upper endpoint to the cap plus the new shift. Prepending a grant adds
50 to the shift and can raise the lower endpoint to the new shift.
When the endpoints meet, every earlier balance gives the same result.
Otherwise the final calculation clips the shifted opening balance to
the remaining interval.

The search needs to look back at most 200 events at a time. A span of
200 requests consumes even a full allowance, so the suffix starts at
zero in that case. The worst case takes linear work in the input length
and at most 200 bytes per temporary event slice, plus the ordered output.
Balanced usage can require scanning the entire history. The method relies
on partial fulfillment and does not apply to all-or-nothing requests.

Run `python3 -B check.py` in this directory with Python 3.10 or later.
The checks compare chronological accounting, table replay and manual
reconciliation for both seeds, every single transition, empty inputs
and histories near the clipping boundaries.
