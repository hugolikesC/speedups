# Conveyor shifts

`cases(seed)["conveyor-shifts"]` returns `((nexts, costs), requests)`. Each
request starts a fresh shift with a belt marker at one of P positions on a
closed track. State `2*i` means stopped at position i, and `2*i + 1` means
moving there. P is 30, 36, 42 or 48. A shift contains a start state and a
tuple of `(command, ticks)` runs. Each tick charges the signed energy cost
at the current state before taking the transition. The reply gives the final
state and total energy. Empty shifts and zero ticks have no effect.

Command 0 stops the belt immediately. The first tick from motion earns a
braking credit against the idle cost. Commands 1, 2 and 3 specify positions
per tick. From rest, the first drive tick pays a launch cost and starts the
belt in place. While moving, the belt advances at the commanded speed with
wraparound. Energy is speed squared plus the sum of rolling resistance and
signed elevation work on the traversed segments. A downhill trip can recover
energy. The generator alternates transport and loading pauses, sometimes
adding a short positioning move before a pause.

## Specialist

`special(spec)` relies on this state numbering, the four transition rules and
divisibility of P by each speed. It reads the costs directly. For speed v,
moving positions with the same residue modulo v form an ordered cycle of
length L = P/v. Let F be its cost prefix array with F[0] = 0. Starting at
cycle index i for n moving ticks, compute `q, j = divmod(i + n, L)`. The belt
ends at cycle index j and uses `q * F[L] + F[j] - F[i]` energy. For a positive
run from rest the table subtracts one tick from the offset and adds the
launch charge. A positive stop run uses the idle rate times the count plus
one correction for braking. Zero runs skip both corrections.

Cycle and prefix tuples are shared by all entries on each cycle. For S states
and M commands, setup time and storage are O(SM). Each request takes O(r)
arithmetic operations for r runs and O(1) auxiliary integers, whose sizes
depend on the counts and accumulated total. No requests are retained.
Arbitrary transition tables are outside the specialist's scope.

## Replay

From this directory, run `python3 -B check.py` with CPython 3.10 or later.
The checks compare both seeded samples with literal stepping, exercise cycle
boundaries, verify maximum counts by repeated squaring, and recheck saved
answers after interleaving independent engines.

```python
from workload import cases, special

spec, requests = cases(1)["conveyor-shifts"]
belt = special(spec)
assert belt.apply((0, ((1, 3), (0, 2)))) == (4, 41)
```

The launch costs 24. Two advances cost 15 each, braking costs −15, and the
last idle tick costs 2. The marker finishes stopped at position 2.
