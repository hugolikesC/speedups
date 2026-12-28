# First advertised fare at a transit stop

A transit operator checks fare notices against a day of departure board entries. For each advertised stop and price, find the first zero-based row showing that net fare at that stop on any line. Return −1 when it never appeared. Keep repeated requests and their original order.

## Records

Each synthetic entry contains six integers in order.

| Field | Meaning |
| --- | --- |
| Minute | Minutes since midnight |
| Stop | Three-digit stop code |
| Line | Local or shuttle service number |
| Fare | Standard price in cents |
| Supplement | Additional charge in cents |
| Credit | Discount in cents |

Net cents equal fare plus supplement minus credit, in the range 0 through 9,999. A notice encodes the stop followed by four decimal digits of net cents. For example, 2010260 means stop 201 and 260 cents. The log is chronological. Row order resolves ties, including when different charge components give the same total. The notices come from tariff schedules independently of the generated log.

## Two batches

The ordinary day runs from 6 am to 10 pm. Sixteen fictional stops on four lines each have a departure every 15 minutes with small variations in departure time. The commuter supplement is 65 cents and the midday credit is 40 cents. There are 1,024 rows and 40 notices, including four withdrawn prices.

The event day retains that whole day and adds 360 departures in the next hour. Twelve stops each get a shuttle every two minutes. Three routes charge different supplements and a credit starts halfway through the hour. The 68 notices include ordinary fares, repeat notices and 12 prices for a cancelled fourth route. Most matching notices first appear during the extra hour.

## Lookup and checks

`project(row)` computes the encoded stop and fare. The hand-written baseline `special(rows, requests)` uses the same arithmetic inline and builds a fresh dictionary. It keeps the first position for each distinct key and answers the requests in order. It reads the entire log even for an early match. The lookup checks for the presence of a posted price. It cannot establish that a specific line ran or that a rider paid the advertised amount.

Run `python3 -B check.py` with Python 3.10 or later. The independent reference decodes each notice and scans the unindexed rows. Checks cover both batches for seeds 1 and 2, tied timestamps, free fares, missing keys, reversed requests and the last possible match.
