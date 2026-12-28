# Library hold labels and room bookings

A public library plans label printing for 12 branches with six pickup
windows per day. Each branch and window has one print packet. A preview
lists the four packets requiring the most printer slots, with ties settled
by request order. Each ticket contains the packet number and the exact
number of labels to print. Packet numbers start at zero and equal six
times the branch number plus the window number.

Each individual hold needs a pickup shelf label. A group can collect one
copy per usable seat in its booked room. Remaining copies go to the hold
shelf. Without a booking all group copies go there. Replacement shelf tags
use the same label stock.

For example, 48 individual holds, 16 group copies, ten usable seats and
four replacement tags require 58 labels. Moving the booking to another
ten-seat room leaves that total unchanged. If four seats in the new room
then become unavailable, the packet needs 62 labels.

## From a booking to a priority

The first query layer subtracts blocked seats from room capacity. The
next asks about the room chosen for a group, only when that group has
copies and a booking. The last combines the overflow with individual
holds and replacement tags. Several windows can use the same room at
different times. Changing a room choice changes which seat counts matter,
even when the current overflow stays the same.

The label totals feed `map`, which rounds each packet up to sheets of 12.
The `then` step estimates half-minute printer slots. A nonempty run allows
20 seconds for setup, eight per sheet and 15 per reload after each stack
of ten sheets, rounded up once at the end. Empty packets take zero slots.
These are planning assumptions. Different totals can use the same sheet
count, and different sheet counts can tie on slots. The positions from
`top(4)` select the original packet numbers and label totals.

## Input and sessions

The initial tuple holds 24 pairs of seat count and blocked count, two
rooms per branch. Next come 72 four-field orders in packet order. Each
gives individual holds, group copies, replacement tags and either local
room 0, local room 1 or `None`. Counts are nonnegative integers and
blocked seats cannot exceed capacity. Each frame applies absolute input
replacements before previewing at least four requested packets. Repeated
requests keep their positions. A preview never prints or consumes stock.

The local session reviews one day four times per window. A few counts or
bookings change and completed windows leave the list. The turnover
session previews a new day and delivery route each frame, replacing most
inputs. Fresh Python computes each requested total directly and uses a
stable sort. Short lists, cheap sheet calculations and daily replacement
of orders can leave little work to offset query tracking and ranking
setup.
