# Recompute only the affected calculations

The [package guide](../../docs/graph.md) shows how to declare a fixed graph
or supply an indexed plan. The [short report](SUMMARY.md) explains why
stopping a change can help even when many inputs are edited.

## Read the evidence

- The [plan](PLAN.md) specifies two full recomputations, six candidates,
  five development families and six separate test families.
- The [selection](CHOICE.md) locks F before looking at test generators.
  The [timings](RESULTS.md) include individual losses and the number of
  callbacks each program ran. Test families span [page previews](N/README.md),
  [sensor dashboards](O/README.md), [planning](P/README.md),
  [stock and assembly](Q/README.md), [workloads and multipliers](R/README.md)
  and [render scheduling and standings](S/README.md).
- [Stale-state checks](G/README.md), an [independent oracle](H/README.md)
  and [transition and memory tests](verification/README.md) exercise
  correctness beyond these programs. The [package replay](package/README.md)
  rebinds the same plans through both public APIs.
- [Catalogs](catalog/RESULTS.md) test the same engine on four public histories.
  [Applications](../pipeline/RESULTS.md) include complete output formatting
  and a matched comparison with hand-written calculations.

## Run from this directory

Use Python 3.10 or newer. These checks require no network or compiler.
The catalog recordings include compressed file metadata for offline replay.

~~~sh
python3 -B -bb compare.py --audit
python3 -B tables.py
python3 -B compare.py --replay test
python3 -B -bb verification/check.py
python3 -B -bb package/check.py
python3 -B catalog/tables.py
~~~

For fresh test timings choose a new path. This comparison depends on the
published development recording and selection. Replaying another
development run does not change the original choice.

~~~sh
PYTHONHASHSEED=280173 python3 -B compare.py --measure test --out new.json
python3 -B compare.py --verify new.json
~~~

Each method gets the same inputs, operations, targets and updates. The
full traversal methods use [direct.py](direct.py). A–F are in separate
directories. This code assumes total, deterministic, side-effect-free
functions and plain immutable scalar values. Do not reuse results of calls
that depend on hidden state.
