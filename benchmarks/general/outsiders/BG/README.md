# Previewing an offline museum kiosk

This workload uses the **stock** operation from target BG. After the core
guide is installed, a kiosk has 240 MiB left for optional exhibit images.
Each pack is an indivisible download. The installer considers packs in
gallery priority order, reserves space for a pack if it fits and otherwise
skips it. A later, smaller pack may still fit. Each preview reports free
space and the total size of skipped packs in KiB. The final ordered list
includes every requested pack, even those skipped or edited after the
last preview.

The initial state is (245760, 0). A pack is a negative integer giving
its space demand. For instance, with 10 KiB free, demands of 7, 6 and 3
KiB leave zero free and 6 KiB skipped. This is a fixed budget with no
replenishment. Edits replace and reorder groups of items.

## Traffic

Both jobs start from 28 galleries of 9 to 15 packs each, with pack sizes
from 320 to 1320 KiB. The local seed determines the catalog and edits.

* **Ordinary** starts with a preview. The editor makes ten gallery revisions,
  previewing each new export and then enlarging one featured image.
  Every third revision also moves a gallery. Deletion and reinsertion
  produce a single preview after the move.
* **Adverse** changes the global image quality through 18 settings.
  Each export replaces the full list with pack sizes scaled from the
  original, rounded to whole KiB. No unchanged piece survives a full
  replacement, even if some sizes happen to match.

## Specialist

The control maintains the balance for a prefix, the balance if every
request were accepted, and the largest signed change observed so far.
Each splice adjusts both balances. If an edit straddles the prefix
boundary, the known prefix ends just before that edit.

With only nonpositive changes, a prefix fits exactly when its balance
is nonnegative. On a read, the control retreats or advances the boundary
to the longest fitting prefix. It then tries the packs after the first
rejection until even the smallest pack seen so far could not fit. Keeping
that bound after a deletion can cause extra checks. Skipped
space equals final free space minus the balance for accepting everything.
The initial missed amount is added to that difference. A positive credit
invalidates the monotonicity argument, so the control uses ordered replay
after observing one. It processes edits online and reuses unchanged replies.

Setup and final copying are linear in list length. List splices can move
a full list of references. A preview can traverse the whole list if the
boundary moves far or many small packs remain possible. Storage is linear
in the live list and saved replies.

Run `python3 -B check.py /path/to/trial.py` here with Python 3.10 or later.
The checks compare the specialist and all three target methods with full
replay, including exact types, order, saved replies and unobserved edits.
