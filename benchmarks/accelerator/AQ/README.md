# Clothing catalogue parcel bands

A clothing shop estimates the dispatch weight of each variant sold on its own. Several designs use the same garment cut and fabric. The shop treats colour and print as weight neutral. An item code is 10000 times the style number plus 100 times the colour number, ten times the cut number and the size grade. Cut and grade each occupy a single decimal digit.

Each frame requests a batch of estimates. The answer contains one integer per item in request order, including repeats. The garment specifications and packaging stay fixed throughout a job. There are no mutable fields.

## Requests

Ordinary traffic represents 28 batches of 140 to 239 requests each. About three in five requests come from 80 staple variants across ten styles. The rest draw from 1,014 other styles with two to eight colours and ten grades. This mix keeps a popular set in circulation while introducing many seldom requested codes.

The adverse case models a seasonal catalogue upload. Each of 24 batches introduces five to seven styles in three or four colours, with the full size range for every colour. Every variant code is new. A cache keyed by the entire code gets no hits during this upload.

## From garment to dispatch unit

Each cut has a base fabric area and an additional area per grade, both in square centimetres. Multiply the area by the fabric density in grams per square metre and divide by 10,000 to obtain the fabric mass in grams. The score rounds this up to whole grams, then adds the cut's trim and 18 grams of wrapping. The second stage rounds up to a count of 50 gram units.

For example, tee code 10505 uses 8,400 square centimetres of fabric at 150 grams per square metre. Its 126 grams of fabric plus 24 grams of trim and wrap fill exactly three units. Code 10506 adds 400 square centimetres and reaches 156 grams, requiring four units. Code 10705 changes the colour of the first tee and still needs three units.

## Computing the answer once per cut and grade

The specialist builds a fresh table for all 100 combinations before consuming the first frame. It starts each cut with its packed mass in ten-thousandths of a gram and advances by the same fabric mass per grade. A 50 gram unit contains 500,000 of these smaller units. Adding 499,999 and taking the integer quotient by 500,000 rounds up exactly.

This single rounding gives the same result as both stages. Trim and wrapping weigh whole grams, so they can be added before rounding. A whole number of dispatch units covers a whole number of grams. Such a capacity covers the unrounded mass exactly when it also covers the mass rounded up to whole grams. The smallest sufficient unit count is therefore unchanged.

Each request now needs one remainder modulo 100 and one indexed read to select its answer. The table follows cut then grade order, so this remainder gives the correct index for every code. Construction costs 100 entries per job, even if only one cut appears. Besides the answers and temporary storage for one frame, table space is fixed. All input positions still have to be visited and emitted.

## Transfer to a runtime

A pure pipeline can expose a key projection and a function of that key. Here the projection is the remainder modulo 100. A runtime could evaluate the complete function of the key, including the second stage, once per reachable key and store the results in a dense array. It could also fill slots on first use if setup is expensive or few keys occur. This works even when the runtime keeps both rounding steps.

Correctness requires a guarantee that equal keys give equal answers across the lifetime of the table. Sampled agreement alone cannot establish that guarantee. A variant-specific embellishment would require more information in the key. Changing a garment specification would require refreshing its entries. Large or sparse key spaces may make a dense table impractical.
