# Catalog links from product numbers

A store exports a product feed and publishes one page for each catalog category. Several variants of a product can link to the same page. A product number is a six-byte unsigned integer in big-endian order. The first four bytes give the category tag used in the feed. The last two hold the variant number.

The tag starts with a department letter from A through H, followed by a section letter from A through Z and a two-digit family number. The eight department names are fixed parts of the catalog schema. For example, product `0x47423237002A` has variant 42 and tag `GB27`. Its page is `/catalog/garden/b/gb27.html`. The section directory groups files within the department. The full tag keeps the file name unique when pages from different directories are collected together.

## Building links

The direct version extracts the four tag bytes, looks up the department, lowercases the ASCII tag and formats the link. A batch with many variants can share the second step by comparing tag values. Grouping whole product numbers would miss that opportunity.

The handwritten batch version drops the variant bits and uses the remaining integer as its lookup key. On a miss, it splits the tag into two pairs of bytes. The letters determine the path through the first two characters of the file name, such as `/catalog/garden/b/gb`. The digits determine the ending, such as `27.html`. Decoding the digits preserves a leading zero. Only the letters need lowercasing. Joining the two parts gives the same text as formatting the whole tag.

There are at most 208 distinct stems and 100 endings, so different tags can share work even in a batch of distinct categories. The batch builds each part on demand and records complete links in a third dictionary. It appends a result at every input position. All three dictionaries start empty and expire on return. Besides the output, storage grows with the number of distinct tags and components seen. Short batches with few shared parts can lose to direct formatting because they pay for several lookups and insertions per link.

## Synthetic records and checks

The generator walks the 20,800 possible tags in steps of 137 from a seed-dependent offset. The step is coprime to 20,800, so the first requested tags are distinct. It cycles through those tags in order and assigns consecutive variant numbers. The largest possible variant is 59,814, which fits in two bytes. Zero records require no tags.

The checks cover hand-decoded examples, every valid category tag, both extremes of the variant field, permutations, repeated products, mixed seeds and batches where the last cycle is incomplete.
