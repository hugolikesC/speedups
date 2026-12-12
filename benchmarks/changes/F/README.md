# Shop navigation and pickup displays

`cases(seed)` in `cases.py` yields two independent streams in a fixed order. All products, categories, locations and edits are invented. Each stream gets a separate random generator derived from the supplied seed. Python 3.10 or later and the standard library are sufficient.

**Catalog links** resolve a card through a promotional pin or its usual listing, then follow the product, category and department to build a URL. Pages are curated. A tile can stay in place when its product moves to a new canonical category. Path edits and temporary unpublishing also change the result. A single missing component can remove a link. The first 40 frames refresh the same 48 cards. The next 40 visit 40 disjoint pages. This reverses request locality while keeping the work at 52 requests per frame, including four repeated links for a featured strip.

**Pickup badges** use an optional message, then the selected store's quantity or stock status, then shipping copy. A blank message suppresses other fields, while zero is a genuine quantity. Stock can change behind an override. The 108 frames contain 105 renders of 80 products plus a four-item comparison bar. Three store switches arrive as edits without requests. An identical displayed count can start depending on a different store.

The streams assume complete edits and in-memory lookups. They exercise shared paths and changing dependencies with no network or database latency. Maintaining a cache can cost more than these short lookups, especially while paging.

Run `python3 -B check.py` here. It applies each frame's entire edit before checking its requests against independent lookups. It verifies exact output types, absent fields, masked edits, repeated reads, reproducibility and the change in locality.
