# Rejoin an existing output row when states agree

The reset shortcut transfers to deterministic page processors if a boundary
fixes both its output and outgoing state. The competing method also detects
agreement without a reset. For the same word, matching starting columns
imply equal occupied widths. Equal emitted balances are equal stock states.
Either match certifies the entire remaining output and final state. An equal
dither pixel does not certify equal carry, so only black is a safe boundary
here.

The competitor samples up to 16 pages for a repeat. With none, it joins
each job's input and performs one linear pass. Otherwise it keeps one
reference row per page and indexes variants by entry state. A new state
repairs a writable copy until agreement or page end. No table survives
the batch.

The strongest challenge is fresh, small pages. A joined scan needs no
per-page search or row cache. Even on repeated pages, repairing r tokens
of a length-L row costs two L-byte copies before assembly. Late agreement
can therefore erase the advantage. The sample can miss later reuse or
select caching after an unrepresentative early repeat. Neither choice
changes answers.

Run `python3 -B check.py path/to/trial.py` to compare complete results,
including empty pages, saturating changes, coincident pixels with different
carries, and repeated pages after a unique opening.
