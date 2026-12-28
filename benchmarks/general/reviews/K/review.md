# When a previous batch is worth keeping

**This is a niche improvement for sparse, unannounced reordering.** The
original positional method loses work when the same inputs move. Indexing
only the displaced inputs recovered every available match on batches of
distinct route maps. It reduced dictionary operations but added temporary
lists. A short-lived dictionary for the whole script used the fewest builds
across the adverse families.

## Test

Run `python3 -B independent.py` with Python 3.10 or newer. Each job prepares
twelve shuttle plans for display in request order. Each plan has forty stops,
a circular service and two express links from every stop. A breadth-first
search returns forty immutable distance bytes giving minimum legs from the
chosen origin. Every search visits all 120 directed links. The one-byte
origin is the complete version for this fixed function.

The script runs four jobs per family with fresh seeds 29 and 83. It checks
all ordered replies after the fourth job. An independent check certifies
each distance field by testing the edge inequalities and requiring a
predecessor one step closer for every stop except the origin. A further
3,200 small transitions cover empty outputs, duplicates, length changes
and version changes.

## Competitors

Direct rebuilds every requested map. Slots checks the old position by
identity or exact byte equality. No permutation is provided. Identity
disables the content comparison. Index constructs a full previous-job
dictionary only on a compatible change. Scope keeps an exact source
dictionary per origin for four jobs, starting with the first request.
Discard it at the end of that scope to bound retention.
These are familiar uses of memoization and dictionary joins. The question
is how much of the previous batch needs indexing.

Residual is the proposed change to `prepare`. Keep the same pure function,
exact built-in bytes inputs and outputs, and immutable tuple contract.
Changing the function object or version rebuilds the batch. On equal-width
batches mark positions where the input object changed. Only those old
inputs enter a temporary dictionary. Copy the old answers and fill those
positions in current order using exact lookups and fresh builds on misses.
A width change falls back to the full previous-job index.

An identity hit is safe because the inputs are immutable. For a changed
position, any equal old input omitted from the dictionary must still appear
at its old position in the new batch. That would make the same value occur
twice. Therefore distinct current inputs guarantee the same build count as
the full previous-job index. Duplicates can cost extra builds. They cannot
change results.

## Results including setup

Each cell counts complete searches per seed out of 48 requested maps.
The seeds change the networks and moves. Counts agree because the changes
have the same structure.

| Four jobs | Direct | Slots | Identity | Index | Scope | Residual |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Two swaps and one link edit per revision | 48 | 27 | 27 | 15 | 15 | 15 |
| Same revisions with fresh byte copies | 48 | 27 | 48 | 15 | 15 | 15 |
| Repeat the first six maps in the last six positions | 48 | 30 | 30 | 18 | 12 | 30 |
| Alternate two origins on the same plans | 48 | 48 | 48 | 48 | 24 | 48 |
| Replace all plans every time | 48 | 48 | 48 | 48 | 48 | 48 |

All methods build twelve maps on first use. On the swaps, Slots visits
3,240 links and Residual visits 1,800. Index and Residual each check three
versions. Index performs 36 key insertions and 36 lookups. Residual does
15 of each, plus 36 identity checks, 15 temporary position writes and 51
temporary answer-list writes. Scope does 48 source lookups, 15 insertions
and four version lookups with one version insertion. Every method writes
48 final answer positions.

The script reports these operations separately. `eq_cap` bounds byte
positions compared explicitly by Slots. Source keys are 120 bytes.
Hash caching, internal comparisons and allocation costs can vary. No
elapsed-time conclusion follows. One previous batch holds 1,920 logical
source and result bytes plus its version and references. Old and new batches
can coexist during an update. Scope holds up to 7,680 logical payload bytes
on full turnover. Test-only histories are excluded.

## Where to decline

The smallest duplicate trap is `(A, B)` becoming `(A, A)`. Residual omits
the stationary A, so it builds the second A again. Index finds it. Fresh
copies also defeat the identity filter, leaving full indexing plus the
extra scan. Prefer Index for reconstructed batches, Scope for recurring
older versions when memory permits, and Direct for complete turnover.
Residual needs enough expensive misplaced work to justify the extra scan
and enough stable positions to make the smaller dictionary worthwhile.
