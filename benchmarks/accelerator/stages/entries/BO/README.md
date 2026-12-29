# Picture mat catalog paths

A framing shop imports a numeric supplier ID for each listing. It needs a category breadcrumb for every result in a search, in the original result order. Several listings can offer the same window mat.

The ID has an eight-digit category followed by a seven-digit listing number. Leading zeros are implicit in the integer. The category records a texture digit from 0 through 3, a color digit from 0 through 7 and two three-digit opening dimensions in eighths of an inch. Each dimension can range from 001 through 999. Mats can be rotated, so the shop displays the shorter side first. It reduces fractions exactly and omits a zero whole part.

For example, ID `120680880000042` has listing number 42 and category `12068088`. Texture 1 is Pebbled and color 2 is Sand. The opening measures 68 by 88 eighths of an inch. The shop displays `Window mats > Pebbled > Sand > 8 1/2 x 11 in`.

## Two ways to build the paths

The direct calculation recovers the supplier's fixed-width text code and formats a breadcrumb from it. Repeated codes allow the shop to share the parsing, fraction reduction and formatting work across distinct listings.

The batch implementation keeps the category as an integer. Its decimal fields have fixed widths, so integer division and remainders recover exactly the fields of the padded code. A local dictionary stores each complete path. On a miss the batch can still share a texture and color heading, an opening description or the measurement of one side. Even distinct categories can have a common opening. Reversing the two sides gives distinct supplier codes and the same display text.

All tables start inside the call. Storage beyond the result grows with the observed categories, ordered dimension pairs and side lengths, plus 40 heading slots. A short batch or many unrelated openings can make table setup and insertion cost more than formatting directly.

## Synthetic listings

The input pool combines four textures, eight colors and 64 choices for each side. An odd stride through this power-of-two pool visits distinct combinations before wrapping. Using the position modulo the requested category count selects exactly that many codes. The listing suffix increments independently modulo ten million, so it stays distinct throughout a batch of up to 8192 records.
