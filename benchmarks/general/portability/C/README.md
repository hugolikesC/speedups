# One-way fare quotes for municipal bus lines

A regional ticket service prices journeys for 32 independent transit departments. Each department runs one bidirectional line with its own tariff. The journey planner has already resolved the two stops and joined the tariff to each quote. The service displays both unit prices and the bill for the party.

## Inputs and fare rules

`cases(seed)` produces `ordinary` and `adverse` in that order. Each value is a pair of a tuple of rows and an empty request tuple. All fields are integers. Stop positions are local to the line. Zones increase by one at each boundary along it.

| Index | Meaning |
| --- | --- |
| 0 | Department number |
| 1, 2 | Distinct boarding and destination stop positions, numbered from zero |
| 3, 4 | Corresponding zone numbers |
| 5 | Tariff kind, with 0 for flat, 1 for stages and 2 for zones |
| 6, 7 | Base fare and charge per extra stage or zone in cents |
| 8 | Stop intervals per stage, zero for other tariffs |
| 9 | Maximum adult fare for one ride in cents |
| 10, 11 | Counts of full fare and concession tickets |

A flat ticket costs the base fare. Stage pricing includes the first stage and charges for each further stage started. A ride from stop 3 to stop 7 covers four intervals, so at width four it fits in one stage. Zone pricing adds one charge per boundary crossed. Both directions cost the same. The adult fare is capped before the concession fare is calculated. The latter is half the adult fare rounded up to a multiple of five cents.

`compute(row)` returns an ordered triple of adult fare, concession fare and total in cents. Both unit prices appear even if one ticket count is zero. The total uses the rounded unit prices. The batch baseline `special(rows, requests)` unpacks each row once in a single loop and returns all triples in input order. It starts from scratch on every call.

## Generated traffic

A local seeded generator draws 14 to 24 stops per line, with zones of three to six stops, truncating the last zone as needed. Each line draws one of the three tariffs. Base fares span 150 to 300 cents. Variable tariffs charge 30 to 70 cents per extra unit and cap fares 100 to 250 cents above base. Amounts advance in five-cent increments. Stages cover three to six intervals.

- Ordinary traffic interleaves 8 to 14 quotes from each small department and 64 from each of three commuter lines. On those lines each request has a two in three chance of selecting the trip from the terminus to the central station. Other draws choose two distinct stops uniformly. Each party has a three in four chance of being a solo traveller and otherwise needs two to four tickets. Each ticket has a one in four chance of a concession.
- The adverse stream prepares a fare chart for each terminus. It requests a single adult quote to every other stop in order. Each stop pair appears once per line. Flat fares and shared zones can still produce repeated prices.

This synthetic model excludes route search, transfers, daily fare caps and account history. Run `python3 -B check.py` with Python 3.10 or later. The checks use seeds 1 and 2, compare complete typed results against a separate calculation that counts individual boundaries, and exercise rounding, exact stage ends, reversals, caps and repeated rows.
