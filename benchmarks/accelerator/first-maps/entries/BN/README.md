# Matching studio lighting fixture tags

A lighting inventory stores compact uppercase fixture codes. A printed tag groups the fixture family and lot with a space and adds padding for alignment. To look up a tag, remove every space, uppercase ASCII letters and preserve punctuation and leading zeros. For example, a tag reading "Led 00df034b-0210" becomes "LED00DF034B-0210".

The input is a tuple of printable ASCII byte strings. Each generated field is 20 bytes wide. The seed supplies a hexadecimal lot number, and the final four decimal digits run from 0001 through at most 8192. The suffix makes each tag distinct within the lot. Matching still returns one result per position, including repeated tags.

The batch implementation builds a letter translation table on each call with four or more tags. It joins the tags with a zero byte and removes spaces while translating lowercase letters in one pass over the joined data. Printable ASCII excludes the separator, and translation neither creates nor removes it. Splitting on that exact byte preserves order and even blank entries. Smaller batches use the single-tag operation directly.

The joined and translated buffers require extra space proportional to the batch size. Setup and copying can outweigh any savings on small batches. Frequent duplicates may favor converting each distinct tag once. Binary fields containing zero bytes would invalidate the separator rule.
