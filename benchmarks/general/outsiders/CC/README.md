# Replaying an asset browser outline

This workload uses the `rail` operation from trial CC to check whether a
file is visible after each command in a saved browsing session. The root
is always visible. A child row is visible exactly when its parent is
visible and expanded. Closing a project hides its contents but preserves
the expansion settings of its folders.

Each nonroot row has one incoming pair containing its parent row and the
parent's expansion control. Parents precede children. Siblings share the
same control. Each edit records a control, its assigned bit and a row to
observe. The answer includes the old control bit and the observed row's
visibility after that edit, followed at the end by every final control
and every final visibility bit. The entire session is fixed before replay.

For example, opening a folder inside a collapsed project leaves its files
hidden. Expanding the project then reveals those files. Reassigning the
same expansion bit still produces a reply.

## Traffic

* **Ordinary** replays 20 visits to projects in a five-project library.
  Each project contains two or three folders with two to four files each.
  A visit opens the project, inspects files in one or more folders and
  closes the project. Some folders stay expanded for the next visit.
* **Adverse** previews one project in a library of 14 projects with three
  or four folders each and five to seven files per folder. Few commands
  share the setup cost, and the final answer still covers the whole tree.

Unlike a transit network with alternative routes, the outline has exactly
one path per row. Commands concentrate on a small branch during a visit.
The selected file and its ancestors can appear together repeatedly in
the same history.

## Application control

The specialist stores a mask of ancestor controls for each row. A child
inherits its parent's mask and adds the control on its incoming edge. A
second mask tracks collapsed folders. A row is visible when its path mask
has no bits in common with that mask. Changing a control flips one bit.
Each observation uses one intersection, and the final pass checks all rows.

This control requires single-parent outlines. A shared item with several
independent routes could be visible through any one of them. Combining
their requirements into one mask would incorrectly require all of them.
For R rows, C controls and K edits, the specialist uses O(R + C) integer
masks of at most C bits and O(R + C + K) integer operations. Wide masks
cost more to construct, store and intersect. For shallow trees and short
sessions, walking directly up the parent chain may require less setup.

Run `python3 -B check.py path/to/trial.py` with the CC source. The check
compares all four methods against a parent walk, including exact types,
ordered observations, final state and retained replies. It prints the seed,
case, number of rows including the root, control count and command count.
