# Hottest device

`cases(seed)["hottest-device"]` returns `((initial, 1), requests)`. Each index
identifies one device. Its score is the latest whole-degree Celsius reading.
Apply every `(device, reading)` in a batch before reporting the hottest ID as a
singleton tuple. The smallest ID wins ties. An empty batch repeats the answer.

The synthetic fleet has 64–95 gateways with 64 devices each. Eight devices
under sustained load run at 79–84 °C and report more often. Other devices run
at 35–74 °C. After an empty poll and a one-degree rise and reversal that
exercise the tie rule, each poll combines sparse reports or a gateway refresh
with up to four extra reports from the warmer group. Some polls are empty.
Readings take bounded steps of −1, 0 or +1. Repeated IDs within a poll are
merged before sampling their readings. The generator uses a local seeded
`Random.random()` stream and preserves insertion order.

## Specialist

`special(spec)` handles k = 1. A full scan sets a floor four degrees below
the peak. A list holds exactly the IDs at or above this floor. An inverse
index lets a departing ID exchange places with the last entry in constant
amortized time. The floor stays fixed until the list empties after a batch.

During each batch, the previous winner competes with every incoming reading
at or above the floor. The resulting pair outranks or ties all final readings,
since the old winner covers all untouched IDs. If the pair still exists, it
wins. If the winner cooled, scan the candidate list with explicit ID tie
breaking. When the list is empty, scan all readings and reset the floor.
The four-degree margin affects scan sizes only. The algorithm accepts the
full signed score range and arbitrary valid batches, including full replacements.

Construction and space are O(N). For B updates and H final candidates, the
usual cost is O(1 + B) amortized, plus O(H) for a candidate scan or O(N) for
a refill. A broad tie or a sustained rise can put all N devices on the list.
Successive large drops can force repeated refills.

## Example and replay

```python
from workload import special

fleet = special(((82, 79, 83), 1))
assert fleet.apply(()) == (2,)
assert fleet.apply(((0, 83),)) == (0,)
assert fleet.apply(((0, 75), (2, 76))) == (1,)
```

From this directory, run `python3 -B check.py` with Python 3.10 or later.
The check interleaves both generated streams with toy and stress cases,
compares every answer to a full scan, and rechecks saved replies after the
engines are released.
