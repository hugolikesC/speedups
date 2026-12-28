# One extra polygon can change the cost of every edit

A coverage query asks whether any closed ring contains the origin after
each vertex replacement. The revised implementation shares edge tests
across rings through 128 candidates. At 129 it switches to tracking which
vertices each tested ring read. That switch can discard valuable sharing.
The geometry of the changing part is a better guide to reuse in this case.

## A shared moving corner

Each ring visits a common corner, then (2, 2), its own point (3 + i, 0),
and (2, −2), before returning to the common corner. The corner starts at
(−1, 0). Moving it to (1, 0) excludes the origin from every ring. Moving
it back restores coverage. There are 32 such pairs of edits. All rings
are distinct, and each has exactly two edges touching the edited vertex.

Through 128 rings, only the common corner can ever lie at nonpositive x.
The implementation counts crossings on that side. A closed walk switches
between positive and nonpositive heights an even number of times, so the
two complementary rays have equal parity when the origin belongs to just
one of them. The two retained edges each get one initial test and two
tests per edit. This gives 2 + 4 × 64 = 258 crossing calls.

At 129 rings, the dependency index has to reject all 129 on every outward
move. Moving the corner back retires every rejection because each proof
read that vertex. One successful probe suffices. On the next outward move
the winner expires and all the other rings are still waiting. That gives
32 × (129 + 1) = 4,160 probes, each testing four edges. Direct evaluation
also makes 4,160 probes and has no dependency sets to maintain.

| Rings | Corner motion | Direct edge tests | Revised edge tests | Folded edge tests |
| ---: | --- | ---: | ---: | ---: |
| 128 | Alternating coverage | 16,512 | 258 | 386 |
| 129 | Alternating coverage | 16,640 | 16,640 | 388 |
| 128 | Always covered | 256 | 258 | 386 |
| 129 | Always covered | 256 | 256 | 388 |

The always-covered control alternates the corner between (−2, 0) and
(−1, 0). A first successful probe now suffices after every edit. Counts
for the first two implementations follow from the loops and construction.
The demonstration counts its own calls. The table excludes setup work
other than crossing calls, set operations, output and release. It gives
no elapsed-time comparison.

## Folding the fixed part of a ring

The independent demonstration in `audit.py` marks every vertex that
appears as an edit key anywhere in the batch. For each ring it computes
one parity bit for edges with two fixed endpoints. It also records the
set of remaining undirected edges traversed an odd number of times.
Reversing an edge preserves the crossing test, and two equal contributions
cancel. Consequently each answer is the fixed bit XOR the crossings of
the recorded edges. Rings sharing both terms have the same answer after
every edit. Keeping one representative preserves existence.

The implementation groups these signatures, stores each varying edge's
current crossing once and links it to the groups using it. A replacement
needs one new test per incident varying edge. A changed crossing toggles
its groups and updates the number currently covering the origin. In the
129-ring example, two fixed edges per ring and two shared varying edges
give 260 initial tests. The 64 moves add 128 tests and 64 group toggles.
There is just one group. A separate check places one fixed detour on the
opposite side of the origin. The two rings now have equal varying edges
and opposite fixed bits. Dropping that bit would give an incorrect merge.

This technique requires the batch's edit keys in advance. A newly editable
vertex outside that set would require rebuilding or refining the groups.
With mostly unique varying edges the extra sets can cost more than a
short search. A practical next step is to count distinct varying edges
and group memberships during preparation, choosing shared updates when
many rings reduce to the same tests. For long streams with a persistent
winner, testing that witness before building the index could defer the
setup. The same reduction applies to checking whether any sensor group
has odd parity when only a known subset of sensor readings can change.

## Verification

Run `audit.py` with the original and revised Python source files in that
order. The independent reference uses exact rational intersections,
explicit transition rows and release times plus suffix durations. The
checks compare full tuples, exact Boolean types, edit order and all saved
answers after later jobs. They include every ordered triangle on the
nine-point grid from −1 through 1, reflections and undo, reversed and
repeated edges, large nearly cancelling products, and both sides of
the candidate cutoff. Automaton checks visit all 64 assignments of six
transitions for every word of length zero through three over three
symbols. Schedule checks include repeated jobs, waits and unchanged
writes. Empty inputs and redirected paths are also covered.

All 862 constructed jobs agreed. The folding demonstration was checked
on the 746 coverage jobs only. This is bounded evidence for these cases.
