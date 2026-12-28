# First hits under online edits

A backup first hit helps when the same late answer keeps resurfacing.
Nested temporary hits can evict that backup. The competing method stores
**all current hits**. Only starts touching the edit can change truth.

* For byte markers and vacancies, keep sorted positions. A width-w test
  can first change at `max(0, lo - w + 1)`. Replace starts from there
  through `hi - 1`, translating later positions by the length change.
  Search the new region with w−1 extra bytes to finish overlapping matches.
  Vacancies need only the replacement block and the positions.
* For pressure, keep one byte per sample marking a jump to the next
  sample. Repair the affected pairs and search the flags with
  `bytearray.find`. A one-sample replacement changes at most two flags.

Consider 256 zeros followed by 20, limit 10. Set samples 50 and 10 to
20, then restore 10 and 50 in that order. The first hit moves from 255
to 49, 9, 49 and 255. After initialization, the submitted backup method
tests 1 + 1 + 2 + 207 adjacent differences per cycle. The last search
restarts at 49. The flag method tests eight differences but still searches
flag prefixes spanning 50 + 10 + 50 + 256 bytes. These operations have
different costs.

The idea transfers to fixed-width, position-independent predicates when
every splice is known. The main risk is maintaining information the caller
never needs. A stable early hit lets the submitted method ignore later
edits. Dense overlapping markers or many vacancies can force linear
position shifts here. Flags use linear storage and can require a full
byte search per answer. Buffer splices can still move the entire suffix.

Run `python3 -B check.py path/to/trial.py` with the reviewed module.
