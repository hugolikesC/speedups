# Meeting room search

A planner compares 20 rooms over four working weeks. Each day has 32 quarter-hour slots from 09:00 to 17:00. A meeting needs the **same room** throughout. The planner favours a selected room when available, then the lowest numbered alternative. Missing times and recommendations are `None`. Both time and room zero are valid.

`cases(seed)["room-search"]` returns the initial inputs, question count, callback and 100 synthetic frames. The planner visits matching weekdays across weeks, then revisits them. Each weekly event holds three rooms for an hour on four dates. Confirmation changes 48 cells while the page is hidden. Moving the series changes 96 cells together. Temporary closures hide bookings but preserve them for reopening. The last occurrence is cancelled.

Each of 95 visible pages requests a day summary, counts and recommendations at every start, two masks and room details at a selected time. The focused recommendation appears twice. This gives 8,550 requests in total.

## Input and question layout

Indices are zero-based integers. The 12,885 inputs are integers except for the optional preference.

| Input indices | Values |
| --- | --- |
| 0–4 | Minimum seats, required equipment mask, duration in slots (1–32), allow tentative holds (0/1), preferred room (0–19 or `None`) |
| 5–44 | Capacity and equipment mask per room. Seat counts are positive and masks use three bits |
| 45–84 | Opening and closing slots per day, `0 <= open <= close <= 32`. Closing is exclusive |
| 85–12884 | At `85 + 640*day + 20*time + room`, 0 means free, 1 tentative, 2 booked |

Of 16,080 questions, 0–19 give each room's rejection reason or `None`. The remaining questions use offsets from `20 + 803*day`.

| Offset | Answer |
| --- | --- |
| 0–31 | Open flag per time |
| 32–671 | Status per time and room. Closure takes precedence over room filters, then occupancy |
| 672–703 | Usable room mask at one instant |
| 704–735 | Room mask for a full meeting starting then |
| 736–767 | Number of feasible rooms per start |
| 768–799 | Recommended room per start |
| 800–802 | Total feasible room and start pairs, earliest start, recommended room there |

## Direct calculation

`special(initial, count, compute)` uses the fixed layout. Its `apply(edits, requests)` updates all changed indices before returning answers in order, including duplicates. An empty request tuple still commits the edits. For each day needing aggregates it packs availability into an integer with room `r` at bit `20*t+r`. It intersects this with the hours and the eligible rooms repeated across times. If a set bit represents a run of `k` usable slots, intersecting with a copy shifted right by `20*s` checks another run starting `s` slots later. For `1 <= s <= k` these runs touch or overlap and cover exactly `k+s` slots. Choosing `s = min(k, duration - k)` while `k < duration` doubles the covered length until the last step, so at most five such intersections suffice. Shifts preserve the room and zero extension rules out overruns.

Calendar edits invalidate only affected days. Changing the favourite uses cached masks directly. Other filter or room changes invalidate all reports. A single aggregate request can require building a whole day. This approach assumes the fixed grid, discrete durations and one opening interval per day.

## Verification

Run `python3 -B -bb check.py` with Python 3.10 or newer. A fresh recursive memo per frame reaches 68,909 distinct frame/question pairs for seed 1 and 70,349 for seed 2. Maximum depth is six. Checks include direct enumeration of meetings, every question on initial and final states, all 32 durations, silent boundary edits and interleaved instances.
