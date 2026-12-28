# Finding catalogue pages for a reading list

A digital library stores fixed-size catalogue records in pages of 256 entries. Before retrieving the records, the reader needs one page number per requested record, in order. Both IDs and pages start at zero. Records 0 through 255 occupy page 0. Record 256 starts page 1. Repeated IDs keep their positions.

`unique(seed, n)` interleaves eight synthetic collections. The collections start 100 billion IDs apart. Within one collection the offset advances by one per visit and never exceeds 1023 for 8192 requests. The seed chooses an initial offset below 10 billion. These intervals are disjoint and remain below one trillion.

`convert` divides the nonnegative record ID by 256 and takes the integer quotient. Since 256 is two to the eighth power, `fast` can instead shift each ID right by eight bits. It uses the built-in shift operator with `map` and a repeated shift count. It needs no dictionary or advance preparation.

A long request can contain many distinct records from one page. Three matching positions trigger a check of the minimum and maximum IDs. The page number increases monotonically with the ID, so matching extrema certify that one repeated result fills the whole reply. An outlier anywhere forces the ordinary shift path.

The computation takes linear work and constant auxiliary space beyond the output. Scattered IDs with matching sample positions can incur extra scans. On tiny lists even setting up the iterators can outweigh the arithmetic. The shift assumes this exact page size.

Run `python3 -B -bb check.py` for boundary cases, generated batches and outliers hidden between the sample positions.
