# Independent checks for three-condition filters

Call `audit(run)` from [extra.py](extra.py). It returns a JSON-friendly
dictionary on success and raises `AssertionError` with a batch label,
length, source order and view on a violation. It needs only Python's
standard library. Run the self-tests from this folder with
`python3 -B check.py`.

```python
from extra import audit

def run(predicates, rows):
    a, b, c = predicates
    return [row for row in rows if c(row) and a(row) and b(row)]

print(audit(run))
```

A filter receives three interchangeable Boolean tests and a list of
opaque rows. It must return a list of the passing rows, preserving
identity, order and multiplicity. For each position, rejection requires
an observed false answer. Acceptance requires three true answers, one
per slot. A filter may evaluate further slots after rejection. It gets
one call per slot per position, including pilot work.

## Two views of each batch

- **Aliases.** Distinct empty lists are unhashable, compare equal and can
  have different answers. Some positions refer to the very same list.
  Predicates read an external truth table by identity. The mapping changes
  between batches. Some tuples contain the same callable multiple times.
  For a row appearing `m` times and a callable occupying `r` slots, the
  observed limit is `m*r`. A passing row needs all three calls per
  occurrence. A rejected row needs at least `m` false answers in total.
- **Slots.** Each position receives a distinct unhashable token. Each
  slot receives its own wrapper, even for repeated source predicates.
  Answers stay the same. The audit can now enforce the single-call limit
  and decision evidence separately for every position and slot. Testing
  a token for truth or equality raises an error.

When two arguments are the very same object, a call alone cannot reveal
which occurrence the filter intended. The alias pass checks observable
totals. The slot pass checks individual calls on an equivalent input.
A filter could behave differently on those two views. This finite screen
cannot rule out every form of inspection, hidden state or transient mutation.

Each view covers **311 batches and 38,166 positions**, including 14,097
acceptances. The cases include all eight truth patterns, all 64 ordered
pairs of patterns under each of six predicate permutations, all 21 triples
of source indices with repetition, empty inputs, and lengths through 1,025.
Cuts at indices 94 through 97 include last-row reversals after a uniform
prefix. Longer batches switch the rejecting condition across blocks.
Each candidate gets fresh audit state. Instrumented call totals can vary
with timing decisions and should stay outside performance comparisons.

[check.py](check.py) passes direct, fully eager and reverse-traversal
controls. It requires 14 deliberately broken filters to fail for specific
reasons. These include rechecking pilot work, skipping the last rejection,
sharing answers across aliases, collapsing repeated slots, injecting a
foreign row, stale predicates, mutations and incorrect output identity.
One filter tests the first of each pair twice. The aggregate alias counts
remain legal on that example, and the slot view catches it.
