# Extra link checks after document saves

How much extra work would checking a whole directory after every save
create? Suppose each document is saved once. Each save immediately
rechecks every outgoing link from documents in that direct directory.
There is no batching or reuse.

In a folder of five documents each link is checked five times. One check
would already happen when its source was saved. The other four count
toward the result. The unit is one additional directed link check,
regardless of where the target lives. Nested directories count separately.

The query matches traffic records to folder sizes by directory ID.
The specialist sums weights by ID on the shorter input and scans the
other once. Repeated rows contribute separately. This takes expected
linear work with ordinary dictionary lookups.
