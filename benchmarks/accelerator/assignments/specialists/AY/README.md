# Jumping to a line in a printer log

The queue holds sixteen lines. The line leaving the front has the first payload width. The line entering at the tail has the second because sixteen leaves remainder one on division by three. Each line ends with a carriage return and a line feed.

Over three ticks each offset consumes all three widths plus six terminator bytes. The widths return to their original order. One multiplication accounts for every complete group. With one tick left, each offset adds two bytes and its own payload width. With two ticks left, both add the second width and four bytes. The head also adds the first width and the tail adds the third. The remaining tick count determines the final rotation.

The formula treats the offsets independently, so signed inputs and inconsistent queue lengths still follow the given update. It assumes a fixed three-line pattern and two-byte terminators. It uses a constant number of exact integer operations and temporary values. Integer size grows logarithmically with the tick count.
