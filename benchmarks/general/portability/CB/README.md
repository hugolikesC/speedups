# Find a boarding by stop and fare

A depot checks a fare schedule against uploaded farebox logs. Each request
asks for the first boarding at a stop with a particular net fare. The result
is the zero-based row index in upload order or −1 if absent. An operator can
use that row's reader number and sequence to locate the original entry.
Uploads can arrive out of time order.

## Device formats

Rows are immutable tuples of seven integers in this order.

| Field | Meaning |
|---|---|
| Reader | Device number |
| Sequence | Local record number on that device |
| Stop | Shared stop code from 1 to 99,999 |
| Unit | Cents per device unit, either 1 or 5 |
| Gross | 1 for an amount before discount, 0 for an amount already paid |
| Amount | Fare in device units |
| Discount | Reduction in the same units, recorded in either format |

`project(row)` subtracts the discount only in gross mode, converts the
paid amount to cents and returns `stop * 10000 + paid_cents`. Net fares
range from 0 to 9,999 cents. A gross amount of 50 with a discount of 25
in five-cent units and a net amount of 125 in cents both represent a
125-cent payment. At stop 101 both give the key 1,010,125.

## Batches and checks

`cases(seed)` generates six lines with two reader uploads per line.
Each reader records two to four boardings at each of 24 stops. Full fares
range from 200 to 400 cents in 50-cent steps. Tickets use the full fare,
half fare or a free transfer. The audit samples a stop in each third of
each line and requests all three fares. It also checks for a full fare at
each alighting-only terminus, giving 60 requests in total.

The ordinary batch includes all 12 uploads. The adverse batch models a
partial delivery with only three lines available and the same audit list.
A missing match cannot distinguish delayed uploads from absent sales.
The model assumes valid rows, a common currency and consistent stop codes.

`special(rows, requests)` creates a dictionary of distinct requested keys
with an initial value of −1. A single forward scan fills each index once
and can stop when all keys have matched. Looking up the original requests
preserves their order and duplicates. For N rows and Q requests the
expected cost is O(N + Q) time and O(Q) space, including the result.

Run `python3 -B check.py` here with Python 3.10 or later. It compares
results with separate scans using decoded stop and fare pairs.
