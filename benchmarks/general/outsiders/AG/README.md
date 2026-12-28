# Warehouse route previews during aisle closures

This application uses the `keypad` operation of trial AG to preview the
last location of each saved warehouse walk after a floor plan edit. The
warehouse has nine columns and eight rows, numbered from cell zero at the
upper left in row order. Every walk starts there. Commands 0, 1, 2 and 3
mean east, south, west and north. A blocked step consumes the command and
leaves the location unchanged. Closing one direction leaves the opposite
direction alone.

For example, east followed by south reaches cell 10 on the open floor.
Closing the first eastward gate changes that endpoint to cell 9. An edit
replaces the destination at four times the cell number plus the direction.
The result includes the initial tuple of endpoints and one tuple after
every edit. Walks restart from cell zero for each preview. Duplicates keep
their positions.

## Workloads

* **Ordinary** pick routes follow the main cross aisle, descend a rack
  aisle and enter a side bay. Six maintenance rounds each close four
  directed segments and reopen them in reverse order.
* **Adverse** inspection walks share a dispatch gate, then choose interior
  steps without immediate backtracking. Each of twelve layout tests closes
  that gate, blocks one more segment, reopens the gate and restores the
  segment. The first command of every walk uses the edited gate.

The grid restricts transitions to neighboring cells and stationary steps.
The pick routes share long prefixes, while inspection walks branch early.
These constraints give different traffic from independent random transition
tables and key strings. This is a discrete preview with fixed commands.
It does not plan detours or model travel time.

## Specialist

Build a trie of command prefixes in parent-before-child order. Each prefix
has a single endpoint because the start and the table are common to all
walks. During replay, stamp every transition used with the current version.
A changed transition with no current stamp cannot alter a path. The first
different step would have had to read that transition. Such edits still
update the table so that later diversions see them. Any change to a stamped
transition triggers a full trie replay, even if all endpoints stay the same.

For L input commands, P distinct nonempty prefixes, Q routes and T table
slots, setup takes O(T + L + Q) expected work and O(T + P + Q) space.
Each replay reads P transitions and gathers Q endpoints. Other edits take
constant work and reuse the immutable snapshot. Every edit adds one history
entry. A small edit on just one route can force unnecessary work on all
others. Short, unrelated walks can also leave little prefix sharing to
offset trie construction.

Run `python3 -B check.py PATH_TO_TRIAL_PY` with Python 3.10 or newer. It
checks the three trial methods and the specialist against separate stepwise
replay, including diversions with unchanged endpoints and later edits to
newly used segments.
