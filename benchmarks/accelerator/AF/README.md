# TV guide next-start badges

A guide shows how soon a new programme will begin on any channel in a saved group. One screen can show several overlapping groups and several possible viewing times. Each request gets its own badge, including duplicates and requests for which nothing starts.

## Guide and requests

The guide covers four hours in 16 quarter hours numbered 0 through 15. Each of eight channels has one field per quarter. For example, `q12c7` is channel 7 in quarter 12. Its value is the minute of the first programme start in that quarter, from 0 through 14, or −1 if none starts. Continuing programmes do not count. All 128 fields are present. Each frame replaces the supplied fields before answering its requests.

A request is 256 times the starting quarter plus a nonempty eight-bit channel mask. Bit c selects channel c. Starting quarters range from 0 through 12 so each request covers a full hour. The score is the wait in minutes from that quarter's beginning, or 60 for no start within the hour. The search stops after the first quarter with a start and can stop within that quarter when it finds minute zero.

| Wait in minutes | Badge |
| --- | --- |
| 0 | 0, now |
| 1–4 | 1, within five minutes |
| 5–14 | 2, later this quarter |
| 15–29 | 3, next quarter |
| 30–59 | 4, later in the hour |
| 60 | 5, no start |

For example, request 3 selects channels 0 and 1 at quarter 0. If they start at minutes 7 and 3, the wait is 3 and the badge is 1. If the second listing moves to the next quarter, the wait becomes 7 and the badge becomes 2.

## Two kinds of traffic

Each synthetic stream has 32 frames of 128 to 192 requests. Channels range from frequent bulletins to long features. Ordinary browsing favors overlapping presets and nearby times as the guide scrolls. Polls may leave the guide unchanged, adjust one listing across a quarter boundary or replace one station's schedule. The adverse stream switches regional lineups, replacing the complete guide after each frame and receiving a broad mix of custom groups and times.

## Sharing work across requests

The manual implementation maintains three channel masks per quarter. They indicate starts at minute zero, starts before minute five and any start. A replacement sets or clears just that channel's bit in each mask. The first three badge tests intersect the selected channels with the starting quarter's masks. The next two tests use the following quarter and the union of the final two quarters. Only the low eight request bits participate because all masks fit in one byte.

The earliest start falls below a time threshold exactly when at least one selected channel starts below it. The first successful test therefore gives the same badge as categorizing the minimum wait. A correction from minute 7 to 9 cannot change any badge, even though it can change the exact score.

A runtime that knows the operation is a minimum followed by a nondecreasing category function could maintain membership sets for category thresholds. This also works for departure boards with overlapping groups of routes. It requires a known ordering, a suitable value for absence and a consumer that observes only the category. An exact timestamp or the identity of the winning channel would require more information.

The masks take 128 initial field installations and one per replacement. Each request takes at most five intersection tests. The direct calculation reads up to 32 fields but can finish on its first read. Mask setup and updates may dominate for a small audience or rapidly changing listings.

Run `python3 -B check.py` to compare both paths with an independent enumeration of start times. The checks cover both seeds, a hand-calculated example, all 3,315 request codes on four different guides, exact result types and retained replies.
