# Parcel handling lanes and shipping weight bands

A packing station prints a routing tag for each parcel. The scan is a fixed-width ASCII byte record such as `30x20x10/01500 P0000000000001`. The first 14 characters give three outside dimensions in centimetres and the packed mass in grams. A space separates this specification from a unique parcel number. Each side uses two digits from 01 to 99 and the mass uses five digits from 00001 to 99999.

`prepare` extracts the specification as text. Repeat orders can share the same carton and mass under different parcel numbers. Their tags are interchangeable, so a batch processor can share the work of `finish`.

## Routing rule

These are local rules for a synthetic packing station. Length is the longest side. Girth is twice the sum of the other two sides. A parcel goes to BIN if length is at most 45 cm and length plus girth is at most 130 cm. Of the remaining parcels, BELT accepts up to 75 cm and 200 cm respectively. CART takes the rest.

The three-digit suffix counts half-kilogram units. Each unit covers up to 500 g of mass and 2,500 cubic centimetres of volume. The larger of the two rounded-up counts determines the band. The example occupies 6,000 cubic centimetres, needs three units and fits the bin. Its tag is `BIN-003`. Raising the mass by one gram changes the tag to `BIN-004`.

## Sharing work across different specifications

`fast` keys a local table by the nine bytes through the slash. A new carton shape determines its lane, its minimum tag from volume alone and the greatest mass still covered by that tag. For the example, the comparison key is `30x20x10/01500~`.

For identical carton prefixes, five ASCII digits sort in numeric order. At equal mass the space before the parcel number sorts below the tilde, so the comparison includes the boundary regardless of the number. Clamping the limit to 99999 keeps the comparison valid even for cartons whose volume covers more than the largest encodable mass.

Only heavier parcels need their mass parsed. The tables hold one rule per observed carton and one tag per required lane and band combination, including carton minimums. They can share work even when every full specification differs. A short batch with many different cartons can spend more on making these rules than on direct conversion. The comparison requires fixed widths and the stated separator.

## Synthetic records

Each seed has a separate block of 8,192 parcel numbers. The specification uses only the seed and the requested residue. Multiplication by 19 permutes the 64 carton shapes. Within a shape, multiplication by 37 permutes 128 load levels. Both multipliers are odd and the moduli are powers of two. Even the smallest carton gains at least seven grams between adjacent load levels, so rounding preserves distinct specifications. The largest generated mass fits in five digits.
