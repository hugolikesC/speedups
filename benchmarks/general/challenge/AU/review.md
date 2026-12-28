# Repeated schedules with application-specific shortcuts

The submitted method transfers to deterministic repeated schedules when
the full feedback state recurs quickly. It preserves byte order by saving
one cycle and its output boundaries. **Its main risk is paying for state
discovery when the useful invariant occurs elsewhere.** A long repeated
schedule can have no repeated state within the search window.

Consider capacity 1,000, stock 100 and 100 rounds of changes (9, -7).
Each round starts two units higher. The highest stock reached is 307.
The submitted search probes 32 rounds and executes the remaining 68.
The competitor scans two changes once, verifies both endpoint starts
lie in the safe range 0 through 991, and returns stock 300, the unchanged
tally and empty bytes. No round simulation is needed.

The independent controls use four representations.

* Layout indexes circular token prefixes and jumps between completed
  lines. Cumulative widths determine how many lines to emit while
  leaving the final line open, even when exactly full.
* Dithering computes the tally and residue by division. Its period is
  the scale divided by its greatest common divisor with the schedule
  sum. A bounded cache shares a strip across residual phases.
* Dispatch doubles each eligibility mask to locate the next worker
  with a lowest-set-bit operation. Dense cursor tables and fixed output
  stride remove variable byte offsets. This still uses cycle reuse.
* Inventory skips a linear drift while every within-round prefix stays
  feasible. Clipping rounds retain the exact event sequence. A fixed
  point allows repetition of its complete event block.

These controls require more domain knowledge. Line phases and cursor
tables can cost more than direct execution for short requests. All
methods must materialize the output bytes, and slicing repeated strips
can add temporary copies. The example isolates work avoided and gives
no elapsed-time prediction.

Run `python3 -B check.py /path/to/trial.py` against the reviewed module.
