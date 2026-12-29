# Sorting a warehouse pick board in walking order

A small-parts warehouse prints a separate ticket for each pick. Several tickets can send a worker to the same bin. The display needs a key for each ticket so a stable sort can put the stops in walking order and keep tickets for the same bin in their original order.

A ticket ends with a nine-byte ASCII location such as `12-b-03-Y`. Its four fields are aisle 01 through 64, bay A through Z, level 01 through 08 and bin A through Z. Numbers have two digits. Either letter can be lowercase. The ticket number identifies the individual pick and has no bearing on the route.

Workers enter odd aisles at bay A and even aisles at bay Z. In each bay they work from the bottom level upward, taking bins in the same direction as the aisle. For example, `P1-0004 12-b-03-Y` prepares to `12-B-03-Y`. On aisle 12 the second bay in alphabetical order is the second last on the route, and bin Y is the second bin visited. The six-byte sort key is `12Y03B`. Fixed widths make ordinary byte ordering sufficient. Both implementations return keys in input order and leave sorting to the display.

## First request

The direct calculation extracts and uppercases the location, then splits it into fields and reverses the two letters on even aisles. Shared locations let a batch reuse this second calculation across ticket numbers and letter cases.

The handwritten batch builds an alphabet translation table and a dictionary inside the call. It looks up each canonical location. On a miss it removes the separators and tests the low bit of the last aisle digit. ASCII digits have the same parity as their numeric values. A single translation reverses both letters on even aisles while leaving all digits alone. This also avoids splitting fields, parsing numbers and formatting a new record when every location differs.

For n tickets and k locations the batch stores k dictionary entries and produces n keys. Repeated locations still require slicing, case conversion and lookup. With few tickets or little repetition, setup and dictionary work can outweigh the saved calculations.

## Synthetic tickets

Batch and line numbers distinguish tickets. Each aisle has 5408 locations. The generator advances 5409 positions at a time around 64 aisles, cycling through the first k stops for longer lists. The step is coprime to 5408 because they are consecutive integers and to 64 because it is odd. It therefore visits all 346112 locations before repeating. The starting position depends only on the batch number. Case changes on successive passes disappear during preparation, so the same residue always names the same location.
