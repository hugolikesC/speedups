# Thermostat cycles

`workload.cases(seed)["thermostat-cycles"]` returns a transition and cost table pair and 80 independent schedules. State `s` represents `12 + s/4` °C. Each tick charges for the **current** temperature, adds the selected shift and clips the new state to 0 through 80.

| Symbol | Mode | Shift in quarter degrees | Operating cost |
| --- | --- | ---: | ---: |
| 0 | Hold | 0 | 1 |
| 1, 2 | Passive cooling, warming | −1, +1 | 0, 0 |
| 3, 4 | Normal cooling, heating | −2, +2 | 4, 5 |
| 5, 6 | Boost cooling, heating | −B, +B | 2B + 1, 2B + 2 |

Each tick also costs `max(0, abs(s - target) - radius) ** 2`. The seed selects the target state (32–44), comfort radius (2–4) and boost B (3–5). Each schedule contains 10–20 periods of 144–360 ticks. Passive drift lasts 1–100 ticks, an opposing drive lasts 0–40 ticks and hold fills the remaining time. This is a synthetic controller workload with prescribed modes.

For example, heating from state 79 reaches 80 on the first tick. Two more heating ticks still incur charges at 80 before passive cooling begins.

```python
from workload import cases, special

spec, requests = cases(1)["thermostat-cycles"]
assert special(spec).apply((79, ((4, 3), (1, 2)))) == (78, 9090)
```

## Evaluator

For each moving mode, the two endpoint transitions reveal the signed shift. Let `rate` be the cost at its stopping bound. Starting at the bound with zero remaining steps and zero excess, work back through the states. If state `s` leads to `t`, store

```
hops[s]  = 1 + hops[t]
extra[s] = cost[s] - rate + extra[t]
```

A run of length `n` ends at the bound if `n >= hops[s]`, otherwise at `s + n * shift`. Summing the second identity cancels intermediate terms, giving `n * rate + extra[s] - extra[end]` even after saturation. Hold simply multiplies the current cost by the count.

With S states and M modes, setup takes O(SM) time and space. A request of R runs takes O(R) integer operations and O(1) temporary integers. Exact totals can grow in bit length. The evaluator assumes each mode is a constant clipped shift or an identity. It does not support arbitrary transitions.

Run `python3 -B check.py` from this directory with CPython 3.10 or later. The check compares both seeds and a signed-cost example with a stepwise reference that shortcuts self-loops.
