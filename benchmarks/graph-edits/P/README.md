# Production plans after an edit

Run `python3 -B check.py` in this directory with Python 3.10 or later. Both
synthetic workloads use only the standard library.

```python
from workload import cases

initial, nodes, targets, frames = cases(1)["assembly-dispatch"]
inputs = list(initial)
for edits in frames:
    for index, value in edits.items():
        inputs[index] = value
    values = inputs.copy()
    for fn, parents in nodes:
        values.append(fn(*(values[p] for p in parents)))
    result = tuple(values[t] for t in targets)
```

The first frame is empty and requests the initial result. Each later frame
replaces selected inputs. Every input and computation lies on a path to an
output. All graph values are nonnegative integers.

| Case | Inputs | Computations | Targets | Frames | Full replay calls |
| --- | ---: | ---: | ---: | ---: | ---: |
| `assembly-dispatch` | 347 | 602 | 82 | 96 | 57,792 |
| `tea-replenishment` | 324 | 408 | 140 | 80 | 32,640 |

## Assembly dispatch

A planner revises tomorrow's dispatch estimates for 40 orders. A pair of
pallets supplies each group of four. Housing and board preparation each use
two stations in sequence. Both parts must be ready before assembly, testing
and packing. All seven stations process orders in the same fixed order with
room for work to wait between operations. Each operation starts at the later
of station availability and readiness of all its inputs.

Reports replace an opening time, pallet arrival or processing estimate in
minutes. A board variant can update flash and test times together. Estimated
shifts use the original plan as a reference. Outputs give all 40 packing
times, then all 40 delays past the assigned dispatch slots (zero when on
time), total delay and late order count. This forecast assumes
uninterrupted work and fixed dispatch promises.

## Tea replenishment

A buyer compares demand scenarios for the same six weeks. Each scenario
revises regional forecasts around a common baseline, with shared shifts
by region, blend and week. The plan makes four blends in cartons of one,
two or four tins. Each week it fills the smallest whole batches needed
to cover demand and maintain reserves. Only newly made packs consume
materials. Confirmed supplier deliveries count before additional purchases.

Each week contributes 12 production quantities in blend then carton-size
order, followed by eight additional receipts for four blends in single-tin
portions, three carton sizes and empty tins. The last 20 targets give
closing inventories in that item order. Receipts are requirements for the
week of use. Supplier lead times and production capacity are outside the model.

## Checks

The checker schedules the shop minute by minute and independently posts
inventory withdrawals and whole batches. It compares all targets at every
frame, then checks every node in reverse frame order. An integer generator
and ordered loops make the fixtures reproducible. Pinned SHA-256 traces
cover inputs, topology, targets, edits and all evaluated values.

| Case and seed | Changed inputs per update | Changed node values | Updates leaving outputs unchanged |
| --- | ---: | ---: | ---: |
| Assembly 1 | 0–2 | 2,393 / 57,190 | 6 repeat reports + 59 absorbed edits |
| Assembly 2 | 0–2 | 3,574 / 57,190 | 7 repeat reports + 58 absorbed edits |
| Tea 1 | 203–215 | 28,864 / 32,232 | 0 |
| Tea 2 | 201–215 | 28,856 / 32,232 | 0 |

These comparisons exclude the initial frame. An absorbed edit changes an
input while leaving every target unchanged. An evaluator may have to call a
function to discover that its output stayed equal. The counts describe value
changes and give no timing or speedup estimate.
