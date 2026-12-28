# Testing display positions on a slotted rail

This application uses the translated dot product in **target M**. A layout
editor previews positions for a new display on a rail with existing clips.
A slot contains 1 if blocked and 0 if free. A display footprint contains 1
where it needs a free slot and 0 where it clears the rail. For each proposed
start the editor reports the number of contacts that would hit an obstruction.
Only the zero scores give a clear placement under this model.

The input is `("cost", rail, footprint, starts)`. The last three fields
are integer tuples. Positions start at zero and the whole footprint must
fit. Every requested score is returned in order, including repeats. For
example, a rail of `(1, 1, 0, 1, 0)` and footprint `(1, 0, 1)` give scores
`(2, 0, 1, 2)` for requests `(1, 2, 0, 1)`.

## Two layouts

`cases(seed)` builds a rail of 288 to 352 slots with short clusters of
occupied positions. The ordinary display has five to eight mounting pads,
each two or three slots wide. The adverse case hangs a long banner by two
end hooks. Both use the same rail. The editor requests every legal start
in order of distance from a drop point, preferring the left position on a tie.

The tariff example varies the number of permitted start times. In this
spatial problem the editor requests all positions for both displays.
The banner tests whether a method can take advantage of the empty space
between contacts as the span grows.

## Application specialist

`special(payload)` checks both vectors for binary values before packing.
It packs the rail into one integer with the first slot in the low byte.
Shifting right by eight bits per slot aligns a contact with each possible start.
Sum one shifted rail for each contact. With at most 255 contacts, even
an entirely blocked rail cannot cause a carry between bytes. The byte at
each requested start is therefore its exact collision count.

The call pays for validation, conversion, finding contacts, integer shifts
and additions, unpacking and selection. Each shift can process almost the
whole rail. A short list of starts or many contacts can make that wasteful.
For at most two requests, nonbinary samples or more than 255 contacts,
the specialist evaluates the requested dot products directly. It supports
the cost operation only. The slot model ignores any constraints outside
the footprint and counts obstructed contacts, even if several belong to
the same clip.

Run `python3 -B check.py path/to/trial.py` with the trusted target file and
Python 3.10 or later. The checks compare full tuples and exact types on
seeds 1 and 2 and cover empty and repeated requests, reversed order,
the 255-contact boundary and signed and large integer inputs.
