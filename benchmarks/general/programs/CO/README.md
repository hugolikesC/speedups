# Stop when every input state gives the same answer

A job is `(kind, histories)`. Each history is `(initial_state, event_bytes)`.
Return a tuple containing the final integer state of every history in order.
Histories are immutable, complete and independent. Code 0 resets any state to
zero. Other codes have the following meanings.

| Kind | Valid states | Events |
| --- | --- | --- |
| `"stock"` | 0–12 | 1–3 deliver that many units. 4–6 withdraw 1–3. Clamp after each move. |
| `"wrap"` | 0–24 | 1–12 give the next word width. Use one space after a previous word. If it would overflow 24 columns, begin a line with the new word. |
| `"sensor"` | 0–15 | 1–16 encode samples 0–15. Replace s with (3s + sample + 2) rounded down after division by four. |

`cases(seed)` provides one job per kind plus a second stock job with paired
deliveries and withdrawals. `label()` names the four jobs.

## Algorithm

`direct` applies the arithmetic rules in order. `strong` compiles each
event into a table of all successor states. It finds the last explicit
reset with `bytes.rfind` and runs only the remaining events by table lookup.
Both table-based methods build their tables anew on each call.

`optimized` treats the state coming out of a prefix as an unanswered
question. Starting at the end, maintain the exact result of the suffix for
**every** possible answer. Prepending an event with transition T replaces
the map F by F(T(s)), implemented with `bytes.translate`. If every entry
agrees, the entire prefix can be ignored. Checking just the two endpoints
would be unsafe for word wrapping.

For example, the last four deliveries below fill the store even if it
started empty. The earlier withdrawals cannot affect the result.

```python
from trial import optimized

moves = bytes([6] * 60 + [3] * 4)
assert optimized(("stock", ((9, moves), (7, b"")))) == (12, 7)
```

For n events the search examines at most min(128, floor(n/16)) events.
If several answers remain, run the strong method on the unexamined prefix
and look up its result in the suffix map. After two consecutive unsuccessful
searches, use the strong method for the rest of this job. This limits wasted
work on persistent distinctions. A later change of pattern can forgo savings.

For S states and E event codes, table setup costs O(SE) time and space.
Each backward step examines up to S entries and pads the translation map
to 256 bytes. The current map uses O(S) space. Forward fallback costs
linear time with up to O(n) temporary bytes for slices. All methods
materialize one answer per history. This technique requires a small finite
state space, pure transitions and only a final observation. Paired stock
movements preserve several possible starting values, so the adverse job
pays for validation and still processes every event.

## Replay

Run `python3 -B check.py` here with Python 3.10 or later. Checks include
both seeds, every two-event combination from every state, reset boundaries,
empty histories, nonmonotone transitions, changed order and retained
answers. Each row prints the seed, case, event count, forward steps after
the last reset, backward steps and fallback forward steps. The last two
counts are independently reconstructed. A backward step composes a map,
so step counts alone do not measure execution time.
