# Museum photo view codes

A museum prepares a contact sheet from a manifest of exhibit photographs.
The layout needs one view code for each file, in manifest order. For example,
the name MX-000142-L.tif places a photograph in the left view column. The
other codes are F for front, B for back, R for right, T for top and D for
detail. The manifest and the output codes use ASCII bytes.

The generator takes a consecutive window of a synthetic catalogue. Each
exhibit has six views. Dividing a catalogue position by six gives an exhibit
index and a unique remainder within that exhibit. Each remainder maps to
a different letter, so no two positions produce the same name. The seed
selects the starting position. Exhibit numbers have at least six digits
and can grow wider.

Every valid name ends in a single view letter followed by the four bytes
of .tif. A one-byte slice from the end preserves the code as bytes. Indexing
a single byte directly would produce an integer. This format assumes the
archive has already checked the filenames. A longer extension or a suffix
after the view would require a different rule.

For batches of two or more, fast creates one slice and one operator.itemgetter
to apply it through map. This avoids calling a Python function for each
filename. Empty and singleton batches skip that setup. Each input contributes
one result even when names repeat or different catalogues are interleaved.

Work and result space are linear in the number of names. No lookup table
or previous batch is needed. The setup can cost more than it saves for short
batches. Every occurrence still incurs a slice, so a table of results for
distinct names can be competitive when a few files recur often.
