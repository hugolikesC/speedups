# Independent display maintenance

The submitted reverse index is a useful general technique for opaque, pure
row computations with sparse changes. Its main risk is paying for access
tracking on every evaluation when dependency structure is already available.
A heavily shared cell also triggers full redraws, even on a return to a
previously displayed state.

The challenger uses the same online contract and returns every frame plus
all final cells. It exploits three facts about these applications.

* **Captions.** Build word-to-row lists once. While only one visible word
  changes, its width identifies a complete previous frame. Keep references
  to those required outputs and invalidate the map on a different visible
  word edit. For 96 captions with 64 sharing the edited word and at most
  ten widths, this takes at most 96 + 64 × 9 = 672 row layouts, including
  initialization. The submitted dense fallback uses 96 initial layouts and
  another 96 per effective edit. This comparison counts layouts only.
* **Parcels.** Move the affected set of parcels from the old suffix to the
  new suffix on a reroute, even when both arrival times match. Timing-only
  edits leave membership unchanged. Long, heavily shared paths can make
  set maintenance costly.
* **Bookings.** Register slots through each first solution and extend that
  prefix as needed. An increase can create only windows containing the
  changed slot. A decrease that destroys the winner requires searching
  only after that slot. Previously watched slots can still cause extra
  threshold checks.

The frame lookup transfers to any deterministic display with one changing
input and recurring values. Distinct values or interleaved edits erase
that advantage. Whole frames still cost a tuple copy on recomputation.

Run `python3 -B check.py /path/to/trial.py` with the inspected trial.
The checks compare complete ordered results, exact types and saved frames.
