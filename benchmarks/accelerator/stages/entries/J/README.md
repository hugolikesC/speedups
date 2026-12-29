# Product names for rolls of labels

A packing station prints one product description per roll. The serial number identifies the physical roll and goes on a separate line. Several different rolls can therefore use the same description. The output keeps every request in its original position.

In this synthetic catalogue the low 16 bits of a record hold the product number. The remaining bits hold the serial. `prepare` extracts the product number. `finish` interprets its two bytes.

* The high byte gives the dimensions. Its two four-bit fields count 5 mm steps from a starting width of 25 mm and height of 15 mm.
* The low byte selects the stock and adhesive with two bits each. The last four bits give the number of extra hundreds of labels above 100.

Record 2757172 combines serial 42 with product 4660. Its name is `30 x 25 mm white paper, high tack, 500 labels per roll`.

## Sharing work within one request

`fast` keeps complete names by product number. On a new product it concatenates a size prefix and a variant description. Each fragment depends only on its own byte, so the two tables can reuse text even when every product number differs. Both tables have 256 slots and fill only the entries requested. All three lookups are local to the call.

For d different products, at most d complete names are assembled. The tables add 512 slots and d dictionary entries. A temporary list holds the results while the output tuple is assembled. Tiny batches can pay more for setup than they save. If very few fragments recur, the lookups and string concatenation may also cost more than formatting directly.

## Input construction and checks

`make` assigns consecutive serials within a batch. For each position it takes the remainder after division by k, multiplies that remainder by 997 and adds the starting product. The low 16 bits give the catalogue number. Since 997 is odd, different residues within the supported range give distinct product numbers. The seed supplies the batch and starting product. Raw records stay below 2 raised to the power 43.

Run `python3 -B -bb check.py` for hand calculations, permutations, mixed batches, repeats and comparisons over every catalogue number.
