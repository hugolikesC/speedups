# Finding a fare offer at a transit desk

A ticket desk at a hub receives four published lists of offers. Riders can
buy a new ticket or apply transfer credit. In either mode they can ask for
the lowest fare or the quickest ride. All offers remain in the feed,
including alternatives to the same stop.

A row contains six integers in order.

| Field | Meaning |
|---|---|
| Stop | Positive destination code |
| Mode | 0 for a new ticket, 1 for a qualifying transfer |
| Priority | 0 for lowest fare, 1 for shortest journey |
| Line | Service number |
| Minutes | Journey time |
| Cents | Payable fare after any credit |

The desk sends a single integer `4 * stop + 2 * mode + priority`. The two
low bits select the list. For each request return the first matching
zero-based row index, or `-1` if no offer exists. A transfer refusal and a
new ticket inquiry are separate requests. The published order determines
precedence even when rows for different stops are interleaved.

For example, at stop 7 a local ride costs 200 cents and takes 25 minutes.
The express costs 250 cents and takes 15 minutes. Changing priority selects
the express. Neither service offers transfer credit in this example.

```python
from workload import special

rows = ((7, 0, 0, 11, 25, 200), (7, 0, 0, 12, 15, 250),
        (7, 0, 1, 12, 15, 250), (7, 0, 1, 11, 25, 200))
assert special(rows, (28, 29, 30, 28)) == (0, 2, -1, 0)
```

## Synthetic sessions

Each seed generates 8 to 12 corridors with ten stops apiece. Local and
express fares, journey times and transfer credits differ. The last corridor
does not participate in transfers. Each list sorts by its requested
measure, then the other measure, line and stop. The snapshot has 600 to
920 rows. Both sessions query the same snapshot.

- Ordinary traffic mixes destinations, priority switches and ticket modes.
- The adverse session is a short queue after an event. Riders want two
  nearby stops on the outside corridor. Transfer attempts miss, followed
  by new ticket requests. The small set of distinct requests gives a
  full index little opportunity to repay its setup cost.

The baseline builds a fresh dictionary on each call, keeping the earliest
index for every key. For N offers, Q requests and D distinct keys this
takes expected O(N + Q) work and O(D) auxiliary space plus Q answers.
A separate scan in `check.py` decodes requests and compares the three
fields directly. Run `python3 -B check.py` here with Python 3.10 or newer.

The feed already reflects fares and priorities. Changing tariffs or
reranking live departures would require a new snapshot.
