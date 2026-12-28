# Matching weather reports to station profiles

A receiver attaches the current station profile to each incoming weather
report. A regional registry keeps earlier calibration revisions for audit.
At the start of a batch the registry contains only profiles already in
effect, ordered newest first. A tie retains the registry's supplied order.
The profile stays fixed throughout the batch.

## Data and answers

Each row contains six integers in this order.

1. Effective day on a synthetic calendar
2. District number from 1 to 99
3. Local station number from 1 to 999
4. Site elevation in metres
5. Rain gauge calibration in micrometres of rainfall per tip
6. Temperature correction in hundredths of a degree Celsius

A report carries a district prefix followed by a three-digit station
number. For example, district 14 and station 7 give code 14007.
`project(row)` computes that code from the two registry fields. Each
request returns the first matching zero-based row index or -1 if the
station is unregistered. Repeated requests keep their arrival order.
The answer identifies the row. It does not apply the corrections.

## Traffic

`cases(seed)` creates one immutable registry shared by both batches.
Each of 12 districts has 64 to 72 sites, with an older revision for
12 to 24 sites per district. Both batches contain 64 reports including
eight reports from unregistered stations.

- **Ordinary** models a gateway uploading eight polling rounds. Seven
  registered stations and one new station report in varying order.
  The rest of the registry is idle for this gateway.
- **Adverse** models a restart across the region. Each of 56 registered
  and eight new stations reports once. This removes repeated codes and
  spreads lookups across more districts.

## Baseline and limits

`special(rows, requests)` builds a fresh dictionary for each requested
district. It scans the registry once, retaining the first index for
each local number in those districts. It then reads the dictionaries
in request order. For N rows and Q requests the expected work is
O(N + Q) with ordinary integer hashing. Auxiliary space covers the
requested districts and their distinct registered stations. Even a
single district requires reading every row. Historical queries needing
a different effective date per report require a different lookup.

Run `python3 -B check.py` here on Python 3.10 or later. The checks use
seeds 1 and 2 and a separate linear search with decimal code formatting.
They cover both arrival orders, tied revisions, reused local numbers,
boundary codes, missing stations and exact result types.
