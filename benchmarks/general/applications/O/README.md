# Tightest connections at transit interchanges

A dispatcher needs three connections to inspect first when arranging alternative journeys. At each of 80 interchanges, four arriving services connect to five departures. Each connection has its own scheduled margin after walking to the next platform. The score in seconds is the arrival delay minus the departure delay minus that margin. An arrival four minutes late, an onward departure one minute late and a two-minute margin give a shortfall of 60 seconds. Negative scores mean the passenger still has time to spare.

The synthetic forecasts use half-minute steps. A service revision affects all its connections, and several transfers can have identical scores. Connection IDs follow the initial list order. Larger shortfalls come first, with smaller IDs first on ties. The board ranks schedule risk only. It ignores passenger counts and the availability of alternative journeys.

## A short dispatch session

`cases(seed)` supplies 1,600 initial scores, a display size of three and five requests. The empty opening request gives the dispatcher a list before any regional revision arrives. Four regions then report once each, sending only changed scores for their 20 interchanges. Each connection can change at most once in this session. Returned IDs refer to the original connections even as the order changes.

## Manual implementation

`special(initial, k)` copies the scores. The first call to `apply(batch)` incorporates any replacements and selects the leaders with up to three more positions in reserve. For short lists it selects the largest score values in a heap, then locates their IDs in the score list. Equal values resume the search just after the preceding match. Larger requests use selection by ID with a score key or a full stable sort.

The stored list is an exact prefix of the current ranking. Its last score and ID define a boundary. A new score qualifies if it exceeds that score, or matches it with an ID no larger than the boundary ID. Each request uses the previous boundary throughout the batch. The dispatcher admits qualifying replacements and removes previous leaders who no longer qualify.

Every untouched connection outside the prefix was already below the boundary. Consequently the remaining pool contains every qualifying ID. If at least k remain, ordering the pool gives the exact answer and a new prefix, which may have fewer reserves. If too few remain, the dispatcher selects afresh. It also selects afresh for a full replacement, a large display or a large pool. Repeated empty requests can return the last immutable tuple.

Copying and opening selection both touch the whole input. Incremental requests inspect the changes and the saved prefix, then sort the surviving pool. Many promotions can grow the pool to the size of the input. Falling scores can force repeated full selections. The solver accepts arbitrary legal replacement histories, including repeated changes to the same connection across requests.

## Check

Run `python3 -B check.py` from this directory with Python 3.10 or later. It compares complete ordered replies with a stable full sort after every batch. It interleaves two independent histories, checks saved replies and covers tied boundaries, empty requests, full replacements, score limits and a full-size display.
