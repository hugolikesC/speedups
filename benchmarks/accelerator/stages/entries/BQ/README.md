# Category breadcrumbs for a print catalog

A results page shows the department, product, design and color of each item.
Different print sizes or finishes can have different stock numbers while
sharing the same breadcrumb.

A stock record contains 13 decimal digits, a vertical bar and an ASCII
category path. For example, `0000000000001|wall-art/posters/chevrons/navy-and-gold`
displays as `Wall Art > Posters > Chevrons > Navy & Gold`. Each level uses
lowercase words separated by hyphens. An internal conjunction such as
`-and-` becomes an ampersand with spaces around it.

## Records and categories

Each seed gets a separate block of stock numbers. The largest possible
number is 2 to the power 43, which fits the 13 digits. There are 16 product
paths, 16 designs and 32 colors. Stepping by 547 through their 8,192
combinations visits each combination once because the stride is odd and
the count is a power of two. The generator takes the first k combinations
from the seed's starting point and cycles through them. Changing the batch
length leaves the category for each residue unchanged.

## Formatting a batch

The direct functions decode the path and then title-case the words, shorten
the conjunction and expand the separators. Reusing the raw record would
miss the shared formatting work because each stock number is distinct.

The batch function groups the path bytes in insertion order. ASCII decoding
is one-to-one, so equal byte keys give exactly the same groups as decoded
paths. A single group needs one formatted string. For several groups the
function joins their paths with a zero byte, applies title casing and
replacements to the block, then decodes and splits it. The separator cannot
occur in the printable input. It starts a new word for title casing and
prevents replacements from crossing a record boundary.

When every path differs, the split already gives the requested order.
Otherwise the function associates each label with its path and gathers
the results in input order. All tables and buffers belong to this call.
Small batches can lose to the direct functions because of the setup costs.
With many distinct paths, hashing, copying and holding temporary buffers
can outweigh the benefit of doing the text operations in bulk.
