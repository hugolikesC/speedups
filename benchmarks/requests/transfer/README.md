# Matching the direct calculation path

Read the [plan](PLAN.md) and [measurements](RESULTS.md) for both Python versions. The [package guide](../../../docs/nested.md) explains which checks the caller must supply in trusted mode.

From this directory run the following to regenerate the tables, verify all source and answer fingerprints or measure one group on your own system.

```sh
python3 -B tables.py
python3 -B measure.py --verify previous-313.json project-313.json new-313.json
PYTHONHASHSEED=280173 python3 -B measure.py --measure new --out local.json
```

The original [comparison](../PLAN.md) includes a fresh mapping and a
fresh indexed list. The indexed version calls a bound method for each
question. Method F has a direct path using a local recursive closure.
These two supplementary controls test how far that implementation choice
and whole-cache reuse can go without discovering any dependencies.

Both factories in `controls.py` accept `(initial, count, compute)` and
return an engine with `.apply(edits, requests)`. Each uses a plain list
of current inputs, a bound list lookup for `read`, and a question-indexed
memo filled with `Ellipsis`. The sentinel lies outside the answer domain,
so even `None` is cached. The local `ask` function captures its memo and
callback. A single loop collects roots in order and handles repeated hits
without another Python call. The returned tuple contains all duplicates.
The recursive closure is broken in `finally` before returning.

- `simple` uses a fresh memo on each nonempty request. Even if the entire
  input is unchanged, all distinct reachable questions run again.
- `retained` keeps a single memo while every replacement preserves both
  type and value. At the first actual change it drops the entire memo and
  applies the remaining edits from the same iterator without comparing
  them. This happens even when the changed input was never read, the
  request is empty, or a later edit will reverse the change.

For a pure computation with edges only to lower question IDs, immutable
scalars and no retained callbacks, each memo entry is valid for the whole
current state. Induction on question ID gives the same result as a fresh
calculation. Each reachable question is computed at most once per frame
for `simple` and once per uninterrupted equal state for `retained`. The
latter can still recompute everything after changing a single irrelevant
input. Neither saves read sets, groups, histories or a graph. Storage
apart from results is linear in input slots, possible questions and live
call depth. A fresh list costs time proportional to the entire question
range even for one requested result. Equality of long strings or bytes
can also cost time.

Use identical edits, requests and unwrapped callbacks for timing. Include
construction, edits, output formation and engine release. Keep all answer
tuples until the clock stops. Count callbacks separately and compare exact
ordered values and types. This is a follow-up designed after seeing the
implementation of F. No workload-specific hints enter either factory.

From this directory run `python3 -I -B -S -bb check.py` on Python 3.10+.
The standalone check derives expected values and actual reachable question
sets from a bottom-up evaluator. It checks 199 frames per factory, exact
call sets with no duplicates, no-op and hidden edits, repeated old replies,
unhashable callbacks and 24-deep chains. On CPython it also checks prompt
engine and callback release with automatic cyclic collection disabled.
