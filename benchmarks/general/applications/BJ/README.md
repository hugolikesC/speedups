# Document archive binder editions

A document archive exports a binder of technical manuals. A slot keeps
its place in the binder when an editor replaces an edition or temporarily
withdraws it. The export service receives the complete binary change
journal at each poll, without edit positions.

## Records and result

Each record is two bytes, a document slot from 0 to 255 followed by its
edition. Edition zero withdraws the document. Any other value selects
that edition. The first mention fixes a slot's position, even if that
mention is a withdrawal. The last complete record for the slot wins.

A view consists of two parallel byte strings, the slots in first-mention
order and their current editions. Keep zero editions in this manifest so
a withdrawal can cancel a selection in an earlier fragment. To list the
active documents, pair the strings and skip zero editions.

For example, the records (8, 2), (3, 5), (8, 0), (8, 4) leave slot 8 at
edition 4 ahead of slot 3 at edition 5. A trailing slot byte alone makes
no change until its edition arrives.

The full result of `scan` is a tuple containing the view starting at byte
zero, the view starting at byte one, the byte count modulo two, the first
byte and the last byte. The boundary values are integers or both `None`
for empty input. The first view is the binder manifest for a complete
snapshot. The other fields support concatenation at arbitrary byte cuts.

## Combining fragments

For each alignment, append the new slots in encounter order and overwrite
the editions of existing slots in place. Each fragment already supplies
its first-mention order and last values, so this gives the same view as
reading all records in sequence.

If the left fragment ends between a slot and its edition, `merge` inserts
that boundary record between the two views and uses the right fragment's
byte-one view. Otherwise it uses the byte-zero view. The left byte count
parity determines which alignment needs the boundary record. This rule
reproduces the scan of the concatenation, so grouping fragments differently
preserves the result. The empty summary is an identity.

## Traffic and online baseline

Each seed creates 40 full snapshots. Two thirds of assignment draws target
six popular manuals. Other draws use the whole catalog. One quarter of
assignment draws request withdrawal. Most polls follow a batch of new
records. Other polls allow an undo, correction or unchanged journal.
A transfer can also stop after the first byte of a record.

The manual implementation keeps the last snapshot and two ordered
dictionaries per instance. It checks the entire previous prefix before
reusing its work. On extension it starts at the previous last byte to
complete any split pair in either alignment. A correction or truncation
causes a fresh scan. Each returned view owns immutable bytes.

Scanning takes linear work. Merging touches at most 256 slots per view
per fragment. An extension still requires a prefix comparison, copying
the new suffix with one boundary byte, decoding it and materializing the
views. A late correction can cost both a long comparison and a full scan.
Storage includes the previous journal and at most 256 entries per view.

Run `python3 -B check.py` with Python 3.10 or later for both seeds, an
independent decoder, arbitrary binary cuts, associativity checks, partial
records, interleaved instances and retained answers.
