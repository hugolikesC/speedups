# Roll stock for package labels

A dispatch lane clears an opening list of customer cartons, then repeats a standard packing sequence. Job numbers follow intake order, while the print list follows the order cartons reach the station. Each job prints the copies required for one package. Some cartons with labels on several faces also have a replacement instruction. It prints one copy and rejoins the list at the next package.

The printer advances the roll by the label length plus the gap between labels for each copy. A request specifies the starting job and how many instructions to complete. The answer gives the next job number and the total stock consumed in micrometres.

Requests include fresh starts, resumed dispatch lists and replacements. The model assumes continuous stock replenishment, fixed label dimensions and no extra feed for jams or roll changes.
