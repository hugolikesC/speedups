# Label printer cache histories

These workloads use the move-to-front operation from trial Z. Each packing
line has a printer with room for six rasterized label templates. A print
request promotes its template to the front of the cache, loading it on a
miss and evicting the least recently used template if necessary. Loading
a profile replaces the whole cache with an ordered list of distinct IDs.
The initial cache is empty.

The frozen journal uses the `menu` operation. A slot is a printer, a normal
update carries an integer template ID and a replacement carries a tuple of
up to six IDs, newest first. A read asks for all resident IDs in that order
after exactly the requested number of records. Reads do not change recency.
The output preserves request order and duplicates.

## Traffic

- **Batch handoffs.** Ten lanes each run four batches of 22 to 34 prints.
  Each lane loads a profile initially and may change product family between
  batches. Consecutive orders can reuse a template. Independent lane clocks
  interleave events, with ties resolved by lane number. Each lane requests
  its four end-of-batch inventories together.
- **Rolling upgrade.** A technician reloads one printer at a time in a fleet
  of 32. Each check follows two to six test prints while other devices
  continue processing orders. The report lists printers by number, which
  can differ from installation order.

The production runs have independent handoffs and staggered profile changes.
The upgrade checks have disjoint histories from the relevant profile load
to each observation. This leaves little shared work for a combined scan.
Both streams are synthetic. Templates occupy equal space, and the model
excludes asynchronous evictions and shared caches.

## Specialist

Read backward from each cut, taking the first occurrence of each distinct
template for that printer. Its most recent use determines its position.
Six distinct templates fill the cache and exclude all earlier selections.
If a profile load comes first, append unseen IDs from it in order until the
cache is full or the profile ends. An empty profile also ends the search.

Once the cumulative number of rows inspected reaches the log length and
at least two reads remain, build position lists for the remaining printers
in a single pass. Binary search then locates the last event before each
cut. All setup is local to the call. The index can require linear space,
and the remaining reads may be too short to repay construction. Long runs
of one template can still force repeated searches back to the last load.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or later to
check both seeds and boundary cases against chronological replay.
