# Editing a sequence of byte transformations

Each rule changes one byte at a time with no dependence on other positions.
An editor replaces one rule per request. The answer includes the complete
transformed byte string for the original script and after every edit. The
input bytes stay fixed. Edits address the current script by zero-based index.

```python
from trial import direct, strong, optimized

job = ("keys", b"ABC", (b"AB", b"BC"), ((0, b"AC"),))
assert direct(job) == strong(job) == optimized(job) == (b"CAB", b"BCA")
```

The payload is `(kind, source, commands, edits)`. Both sequences are tuples.
An edit is `(index, replacement_command)`. The three command languages are

- `keys` exchanges the two codes in a two-byte command. A script converts
  shortcut assignments between keyboard layouts.
- `stock` applies a signed change from −255 to 255 to each bin, clipping
  each day to 0 through 255. Deliveries and demand can be revised. Clipping
  after every command makes its position significant.
- `layers` represents eight illustration properties per layer. A command
  `(test, toggle)` flips the second bit when the first is set. Both indices
  range from 0 through 7.

The first three jobs have 64, 128 and 64 commands. Edits focus on nearby
rules toward the start of each script. The fourth jumps between opposite
ends of a key remapping script. These are synthetic editing patterns.

## Three evaluators

All methods compile rules to 256-byte maps on demand using the same local
64-entry LRU. They keep one map reference per active command. Setup,
compilation, maintenance and output construction occur inside each call.
There is no shared cache between calls.

A map A followed by B is `A.translate(B)`. Entry x of the result is
`B[A[x]]`, so composition is associative and order matters. No inverse is
required. The same argument applies to many-to-one operations such as
clipping.

- `direct` applies each rule to the data in order using `bytes.translate`.
- `strong` builds a balanced tree of composed maps. An edit replaces one
  leaf and recomputes only its path to the root. Padding uses the identity.
- `optimized` keeps the last edited position between two sets of cached
  results. At position j, cache entries through j hold prefixes ending
  just before their index. Later entries hold suffixes starting at their
  index. Replacing rule j leaves both adjacent entries valid. Moving
  one step to the right extends the prefix by one rule and overwrites a
  suffix that is no longer needed. Moving left does the reverse. Apply
  the changed rule between its prefix and suffix to obtain the answer.

For inputs through 256 bytes the prefixes operate directly on the data.
Longer inputs use prefix maps, so every cached entry occupies at most
256 payload bytes. If a jump exceeds twice the balanced tree height,
the evaluator discards the moving cache, builds the tree on the already
edited script and uses it for all remaining requests. The choice uses only
the current and past edits. A single long jump can trigger a needless
rebuild and give up later locality.

## Costs and checks

An empty script returns the source. For a nonempty script of n rules and
m input bytes, direct execution translates n × m bytes per changed
version. Tree setup composes fewer than 2n maps. Each tree
edit takes at most ceil(log2 n) map compositions plus one pass over the
input. The moving cache initially builds n − 1 suffix maps. An edit at
distance d takes d prefix or suffix extensions and two translations of
at most 256 bytes, plus the final input pass for long inputs. Equal rule
maps can reuse the previous answer. A short script, scattered edits or
expensive table compilation can leave little benefit. Working storage
scales with the script length times 256, plus the local rule cache.
Keeping every answer after q edits can require (q + 1) × m output bytes.
Position-dependent transformations and rules that inspect adjacent
bytes fall outside this contract.

Run `python3 -B check.py` with Python 3.10 or later. It checks each snapshot
against literal per-byte rules, including empty inputs, saturated states,
non-power-of-two lengths, reversals, repeated edits and the transition to
the tree. It also derives command cache lookups, map builds and sums of
input lengths passed to translation. These lengths exclude compilation,
allocation, comparisons and Python bookkeeping.
