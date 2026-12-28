# Delivery delay board

A dispatcher reviews the twelve deliveries forecast to arrive furthest past the end of their receiving window. The score is predicted arrival minus window end in whole minutes. A negative score means an early arrival. Even if every forecast is early, the board still shows the twelve highest scores. Equal scores favor the smaller delivery ID.

The synthetic plan has 180 routes with eight to sixteen stops each. Stops share a route delay and have individual variation. Some routes start with a disruption and receive more frequent updates. The first of 48 polls asks for the initial board. Later polls can have no changes or revise one to four nearby stops on a route. Each revision supplies an absolute replacement score.

## Online selection

`special(initial, k)` copies the scores and selects up to twice the requested count. The first page is displayed and the second provides replacements. The stored keys are pairs of negative score and delivery ID in increasing order. For example, if ID 9 is last on the board with a delay of 15 minutes, ID 4 reaching 15 can displace it. ID 10 reaching 15 cannot.

The initial scan keeps the worst candidate at the root of a small heap. IDs arrive in increasing order, so a tie with the root always loses. Only a higher score requires a heap replacement. When the two pages hold all deliveries the specialist sorts them directly.

The sorted list holds exactly the keys at or ahead of a stored cutoff. The delivery that set this cutoff may later drop out. If the old and new scores both fall below the threshold, only the score needs updating. Otherwise the specialist uses binary search to remove an old qualifying key or insert a new one as needed. The cutoff stays fixed throughout a batch. Trimming an oversized list tightens it. If fewer than k entries remain, the board selects again from all scores. Otherwise all omitted keys follow the stored entries, so the first k are exact.

`apply(batch)` returns the complete ordered tuple of IDs. If no edit touches the old leading range or enters it, the previous tuple remains valid. No future edits are needed.

## Costs and checks

The initial selection scans all scores. List insertions can shift many entries when k is large. To limit repeated insertions the implementation selects afresh when the square of the batch size exceeds the number of deliveries. This heuristic can rebuild even for irrelevant changes. Frequent drops among leading deliveries can also exhaust the reserve.

Run `python3 -B check.py` for stable full-sort comparisons after every poll, including empty requests, ties, extreme scores, retained replies and interleaved independent instances.
