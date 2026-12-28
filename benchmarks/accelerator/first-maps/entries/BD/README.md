# Shelf levels for packing slips

A packing station receives one scan per box. The slip printer needs a
single uppercase shelf level beside each box, in scan order. For example,
A03-b17/0123456789 identifies zone A, aisle 03, level b, slot 17 and box
0123456789. The slip shows B. Two label printers use different letter
cases for levels A through F.

Each scan has exactly 18 printable ASCII characters. The synthetic route
visits adjacent slots, advancing the shelf level after slot 24. The seed
sets the starting location and box number. Consecutive box numbers wrap
modulo ten billion, so a batch of at most 8192 cannot repeat a number.

## Extracting a column

The single-box operation uppercases the fifth character. The batch
operation joins the scans without separators. The level of box i then
occupies position 18 times i plus 4, counting from zero. A slice with
stride 18 collects the letters in order, including every duplicate. One
uppercase operation handles the entire column. Each ASCII level maps to
exactly one character, so splitting that string into a tuple yields one
result per scan.

Both approaches take linear work. Joining copies all 18 characters per
box and needs temporary storage proportional to the batch size. This can
cost more than direct indexing for small batches or when memory is tight.
Variable-width records could shift every subsequent level, and arbitrary
Unicode case conversion could expand a letter. The batch operation relies
on the fixed ASCII format and performs no validation.
