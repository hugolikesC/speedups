# Printing labels for craft vinyl

Each roll has a separate print ticket so the packing desk can track the
job. Rolls of the same product and size get identical labels. The export
starts with a 14-digit ticket number and a vertical bar. Width in
millimetres and length in centimetres each occupy four decimal digits,
separated by a lowercase x. Another vertical bar precedes the product
name. Names use printable ASCII without vertical bars.

For example, `00000000000001|0100x0075|Ocean matte vinyl` becomes
`0100x0075|Ocean matte vinyl` after `prepare` drops the tracking field.
Then `finish` renders `OCEAN MATTE VINYL / 100 mm x 0.75 m`. The scalar
version parses the dimensions as integers and divides the length by
100 to obtain whole metres and the two remaining digits.

## Sharing work on the first print run

`fast` builds two dictionaries during a single traversal. The complete
product specification identifies the finished text, so a repeat needs
only a slice and a lookup. Even when every product specification differs,
several colours or finishes can use the same size. The second dictionary
shares the size suffix across these products.

The fixed decimal fields allow the suffix to be built directly from text.
Stripping leading zeros gives the width and whole metres, keeping a zero
when all the digits are zero. The final two length digits stay intact,
including any leading zero. Every ticket adds one result in input order.
Both dictionaries expire at the end of the call. Their space grows with
the number of different specifications and sizes. Building them can cost
more than direct rendering for small jobs or jobs with little reuse.

## Synthetic catalogue and checks

`make(seed, n, k)` assigns a distinct serial to each ticket. The remaining
fields depend only on the seed and position modulo k. The catalogue has
64 distinct names and 128 sizes. Dividing the shifted position residue
by 64 gives a cycle and a style. The style determines the name. Adding
the style to the cycle modulo 128 selects the size. A name and size thus
recover the style and the cycle modulo 128, hence the shifted residue
modulo 8,192. The first k residues are distinct for every supported k.

Run `python3 -B -bb check.py` to compare both renderers with hand examples
and independent decimal formatting. Checks include nondividing group
counts, two complete catalogues, reordered tickets and mixed print runs.
