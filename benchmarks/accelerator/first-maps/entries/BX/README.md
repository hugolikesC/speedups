# Filing scanned periodical leaves

A library exports a list of TIFF filenames for digitized periodicals. Each
numeric identifier packs the title number, volume, issue and scanned leaf
from left to right. The last three fields each occupy three decimal places.
Every field in the name has at least three digits, so the generated names
sort in catalogue order. For example, title 4, volume 7, issue 9 and leaf 2
give the number 4007009002 and the filename `004_007_009_002.tif`.

The synthetic catalogue contains 900 titles, 100 volumes per title, 52
issues per volume and 256 scans per issue. All four fields start at one.
The seed selects a starting position by multiplying by 1000003 modulo the
catalogue size. The multiplier shares no factor with the size, whose only
prime factors are 2, 3, 5 and 13. A run of up to 8192 consecutive positions
cannot repeat, even across the wrap. Packing preserves distinctness because
every field fits in three digits.

## Conversion

`convert` unpacks three fields by division with remainder and formats all
four separately. For identifiers below one trillion, `fast` formats the
whole integer in one operation. Decimal grouping from the right places
underscores at exactly the field boundaries. Width 15 includes three
underscores and twelve digits with leading zeros. The allowed input range
is zero through one trillion inclusive. A batch containing the upper
endpoint uses the separate fields so the four-digit title 1000 stays intact.

For 16 or more requests a local dictionary counts distinct identifiers.
If at least a quarter of requests are repeats, the function fills in one
name per key and looks up each original position. A single distinct name
can fill the whole tuple directly. Only the dictionary values change during
formatting. Other batches format every position. Both paths preserve order
and duplicates without relying on the order of the catalogue.

These thresholds are heuristics. The dictionary takes space proportional
to the distinct count and can add unused work on nearly unique batches.
Short batches can miss reuse. The endpoint fallback also gives up grouped
formatting for the other items in that batch.
