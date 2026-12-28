# Park amenity map tile keys

A park map groups nearby fixtures of the same kind, such as benches or
picnic tables, for a less detailed view. Each input is a nonnegative integer
up to 1,000,000,000,000. Bits 0 through 3 hold the amenity kind, bits 4
through 15 hold metres east, bits 16 through 27 hold metres north, and the
remaining high bits identify the park. Both axes start at the southwest
corner of a 4,096 metre square.

Each output uses the same format, with the coordinates snapped down to the
southwest corner of a 64 metre square. For instance, east 130 and north 127
become east 128 and north 64. The park and kind stay the same. Every fixture
gets a key in input order so a later grouping step can count even the
fixtures that share a key.

The generator lays out eight rows of eight plots per park. Each plot holds
four fixtures spaced eight metres apart. Their within-plot coordinates stay
between 128 and 407 metres on both axes, so different plots cannot overlap.
The seed sets the first park, type and placement offsets. At most 32 parks
are needed for 8,192 fixtures, and the largest possible park code is 1,054.
All generated codes therefore fit in 39 bits. Generation uses only integer
arithmetic and ordered iteration.

The single-item function decodes the fields, finds the tile row and column
by integer division, and repacks the origin. Because 64 is a power of two,
rounding down removes the lowest six bits of each coordinate. The batch
function applies one integer mask to every input, retaining all other bits
through bit 39. That covers the entire input range. It builds no table and
makes no assumptions about ordering or repetition.

Both paths take linear work. Apart from the returned tuple, the batch
operation needs only a mask and an iterator. Binding the mask and setting
up the iterator can matter for tiny batches. A different tile width or an
origin offset could require actual coordinate arithmetic.
