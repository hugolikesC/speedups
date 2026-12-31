# Staging space for drinking-glass orders

A distributor measures how much space packed orders occupy while awaiting dispatch. Each eight-hour shift close reports cumulative cubic millimetre-hours since hour zero. Divide by a billion for cubic metre-hours. Subtract consecutive totals to isolate one shift.

The input contains shift closes, warehouse postings, n order lines and a catalogue of carton dimensions in millimetres. Each line earns a free carton per dozen purchased. Glass styles can share packaging. Repeated lines represent separate lots.

Each close includes postings through that hour. Order numbers identify their lines and style codes identify the cartons. A booking adds carton volume times elapsed hours. Dispatch subtracts the hours after departure, leaving only the occupied interval. The count measures line postings to date, including those exactly at the cutoff. A close before the first booking has no result.

The model assumes whole-order dispatch and ignores pallet gaps, stacking constraints and partial shipments.
