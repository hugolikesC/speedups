# Transit delay board

`cases(seed)["transit-delays"]` returns `((initial, k), requests)`. Each
route has 24 consecutive stop IDs. The score is the forecast delay in
whole minutes, with negative values for early service. Most reports revise
one to five adjacent stops on a single route. Each such group includes a
stop drawn from the current top k, the next k or the whole network with
probabilities 70%, 20% and 10%. Two disruptions add route-specific
delays across blocks of routes. Later reports remove those holds, with
forecasts bounded below by three minutes early. Empty reports and repeated
readings are legal. Generation uses only a local seeded `Random.random`.

`special((initial, k))` creates an independent board. Each `apply` commits
a tuple of `(stop_id, new_delay)` readings with no repeated IDs. It returns
the k IDs in descending delay order, breaking ties by smaller ID. The second report
below moves stop 0 ahead of both stops with the same delay.

```python
from workload import special

board = special(((2, 8, 8, -1), 2))
assert board.apply(()) == (1, 2)
assert board.apply(((0, 8), (3, 4))) == (0, 1)
```

## Maintaining the leaders

For N stops the key `id - N * delay` orders the board from smallest key to
largest. A one-minute difference outweighs any ID difference. The board
retains an exact sorted prefix of k to min(2k, N) IDs. During a report it
holds the old last key fixed, appends newcomers crossing that boundary
and counts how many stops finish on its leading side. Each ID occurs at
most once, so this count includes every qualifying stop exactly once.

If the final count is at least k, sorting the candidates and trimming to the count
or 2k, whichever is smaller, restores the prefix. Changes entirely below
the leaders can reuse the previous tuple. If fewer than k qualify, a full
sort replenishes the reserve. A stream that repeatedly demotes the entire
prefix can force this full sort on every report.

Construction and replenishment take O(N log N) time. For b readings and
p newcomers, sorting the candidates without replenishment costs
O(b + (k+p) log(k+p)) time. A report that changes no key in the prefix
and admits no newcomer takes O(1+b). Space is
O(N) including temporary storage. The generator independently sorts the
network to choose leading stops and takes O(N log N) time per such report.

## Replay

Run `python3 -B check.py` in this directory with CPython 3.10 or later.
The checks compare both generated cases (seeds 1 and 2) and stress inputs
with a full stable sort. They also exercise independent boards, tied
cutoffs, full replacement and retained answers after board destruction.
