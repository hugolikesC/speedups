# Shipping weight for boxed print kits

A print shop needs the chargeable shipping weight in grams for each packing ticket. A ticket such as `PACK 00000000010001 QTY=00526` is an ASCII byte string with a 14-digit ticket number and a five-digit quantity. The last five bytes give the number of identical 15 g kits. Zero kits require no shipment.

The shop fills 500-kit cartons first, then uses the smallest carton that fits the remainder. All cartons have a 32 cm by 24 cm base.

| Capacity in kits | Height in cm | Empty weight in g |
| --- | --- | --- |
| 25 | 3 | 80 |
| 100 | 8 | 130 |
| 250 | 17 | 220 |
| 500 | 32 | 340 |

Under this example's shipping rule, every 5 cubic centimetres of outside volume count as one gram. Compare that weight with the actual weight of the carton and its contents. Round the greater weight up to a multiple of 500 g for each carton, then add the rounded weights.

For 526 kits the full carton weighs 7,840 g and counts as 8,000 g. The remaining 26 kits need the 100-kit carton. It weighs 520 g, but its 6,144 cubic centimetres count as 1,229 g after rounding up to grams. That carton contributes 1,500 g, so the ticket returns **9,500 g**.

## Reuse within a batch

`prepare` extracts the quantity. `finish` calculates the full cartons together and handles one possible remainder. Distinct tickets for equal quantities have the same answer. The generator numbers tickets consecutively and cycles through a pool of quantities. Starting from a seed-dependent offset, the pool advances by 137 modulo 10,000 before adding one. The step is coprime to 10,000, so all pool entries are distinct for any requested size up to 8,192.

`fast` keeps a fresh dictionary keyed by the five quantity digits, saving both parsing and calculation on repeats. Different quantities can also share work. A 501-entry list has one slot per possible carton fill, including zero. The calculation fills in the full carton's band first, then adds other bands only when needed.

For a charge of G grams the gross weight can rise to G before the next band. If G equals the minimum set by the carton volume, the interval extends down to the smallest count using this carton. Otherwise gross weight must exceed G minus 500. Inverting those bounds and clipping to the carton limits gives the exact interval. For example, 26 through 91 kits all count as 1,500 g. At 92 kits the gross weight reaches 1,510 g.

The list has a fixed setup cost and the dictionary grows with distinct quantities. Short batches can favor direct calculation. All-distinct tickets with different quantities pay for a dictionary without any exact hits. Neither lookup survives the call.
