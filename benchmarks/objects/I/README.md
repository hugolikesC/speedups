# Event budget and supplier quotes

`records.cases(seed)["event-budget"]` returns 84 complete flat dictionaries for a fictional open-studio fair. Each one has a budget summary followed by fields for 16 services, such as `Café service/quote`. All money is in integer cents.

## One day in the tracker

The planner opens the budget with an updated guest count and any expired offers removed. A second snapshot includes incoming quotes. The comparison view then moves the services with the largest projected overruns to the front, keeping the original order for ties. A fourth snapshot records approvals.

The second and third snapshots have identical keys and values in different insertion orders. Both must be exported in their original order. The data include accented labels, quotation marks, a multiline sign instruction, integer amounts, boolean flags and missing quotes represented by null.

## Budget rules

An unquoted service uses its fixed cost plus a per-guest estimate. A quote replaces that estimate, including the donated printing offer of zero cents. Pending quotes add a round number, an expiry day and terms. An accepted quote locks the price and replaces those fields with a deposit of one quarter of the price, rounded to the nearest cent with half cents rounded up.

On the final valid day the planner accepts a first offer at or below the service cap. A higher offer lapses. The service returns to its estimate for a day before a lower replacement arrives. The planner accepts the replacement on its last valid day, even if it still exceeds the cap. The tracker adds accepted prices to commitments and deducts the full forecast from the budget to show the remaining balance.

## Reproduction

Run in this folder with Python 3.10 or later and the standard library.

```sh
python3 -B -bb check.py
```

| Seed | Total fields | UTF-8 bytes | Key-set changes | Order-only changes | Replacements |
|---|---:|---:|---:|---:|---:|
| 1 | 10,087 | 254,824 | 44 | 21 | 11 |
| 2 | 10,105 | 255,589 | 46 | 21 | 13 |

Changes compare consecutive snapshots. Byte counts include every compact JSON object, with no sorting or trailing newline. The checks verify exact scalar types, insertion order, quote transitions, deposit rounding, totals and deterministic replay. The scenario uses synthetic prices and a simplified approval policy. It omits taxes, currency conversion and actual payments.
