# Finding the first scan of a warehouse transfer

A receiving desk looks up transfer slips from a daily manifest. Each
handheld uploads a batch of pallet scans. A receipt can reach the database
before the corresponding dispatch. Return the first row in upload order
for each slip, using zero-based indices and −1 for a missing slip. Keep
the order and repetitions of the requests.

## Record format

Each row is an eight-integer tuple in the following order.

| Position | Meaning |
|---|---|
| 0 | Handheld number |
| 1 | Scan at dispatch (0) or receipt (1) |
| 2 | Endpoint order set to origin first (0) or scanning site first (1) |
| 3, 4 | Two distinct warehouse numbers from 1 to 99 in that order setting |
| 5 | Slip number from 1 to 9999, issued locally at the origin |
| 6, 7 | Positive pallet number within the transfer and units on that pallet |

Each manifest covers one numbering period. A transfer keeps its origin
and slip number across all pallets and both stages. Its numeric reference
is 10000 times the origin plus the slip number. Only a local-first receipt
puts the origin in field 4. For example, the receipt (10, 1, 1, 18, 11,
42, 2, 36) belongs to transfer 110042 from site 11 to site 18.

## Generated traffic

The generator models eight sites with separate dispatch and receipt
handhelds. Each fleet uses both order settings. Each site ships 22 to 26
transfers of two or three pallets each. The newest six to eight shipments
are still in transit. Two more slips per site await loading.

* The ordinary review takes all uploaded batches in shuffled device order
  and requests 45 shipped transfers and three awaiting loading.
* The adverse review omits two dispatch uploads. It requests the latest
  12 slips from each delayed site, newest first. Only receipt scans can
  supply a match, so many searches must establish absence.

## Baseline and limits

`project(row)` extracts the numeric reference. `special(rows, requests)`
builds a fresh dictionary in one forward pass, retaining the first index
for each reference. Expected work is linear in rows plus requests, with
one dictionary entry per distinct transfer and one result per request.
The full index costs a pass even for early matches. This lookup assumes
valid device settings and cannot distinguish reused slip numbers across
numbering periods or recover event chronology.

Run `python3 -B check.py` with Python 3.10 or newer. It compares both
seeds to a separate linear search that splits the manifest reference
into its two fields. It also checks reversed uploads, repeated requests,
opposite routes sharing a slip number, boundary values and exact types.
