# Garden exhibit setup board

A public garden compares layouts for a plant exhibition. At each revision the crew needs free stand counts, expected waits at three sign printers and the five most urgent setup tickets. Each ticket is assessed independently as the next job. Displaying a ticket reserves no space and adds no print work.

## From a plan to available resources

Each frame contains a complete byte plan and a tuple of at least five outstanding tickets. The plan records committed exhibits only. Letters A through F mark one free stand in the corresponding zone. Lowercase letters mark occupied stands awaiting one printed sign each. Digits 0 through 5 mark finished displays. Aisles and line breaks have no effect. Stands within a zone are interchangeable.

The document scan counts the twelve letters. A single stand occupies one byte, so adding count vectors works across any split. The postprocessing step keeps the six free counts and converts pending signs into three queue delays in minutes. Zones AB, CD and EF share a printer per pair. Each printer takes four minutes per sheet of up to eight signs. Committed signs share sheets, and the next ticket starts a fresh sheet. Rounding happens after merging the whole plan.

## From resources to the next five tickets

A ticket gives a unique number, zone index from 0 through 5, required stands, required signs and minutes until handoff. Quantities and remaining minutes are nonnegative integers. Each ticket needs stands, signs or both.

* Bringing in extra stands takes six minutes per stand beyond the free count. Printing takes the queue delay plus four minutes per sheet, or zero for a job without signs.
* Both preparations start together. After the slower one finishes, setup takes three minutes per stand and one per sign.
* Subtract the handoff allowance and round up to a signed five-minute band. Higher bands come first. Equal bands retain input order.

Each reply pairs the nine resource values in the order above with the five leading ticket numbers. The ordinary implementation counts the bytes afresh and uses a stable sort. The integrated implementation passes the resource values to a watched calculation. Each ticket reads only the zone and printer fields it needs. A change from seven pending signs to eight leaves the printer delay unchanged, while a ninth can change priorities in either zone. The final stages compute the bands and select five positions.

## When reuse helps

The local stream revises a short stretch of one row at a time and occasionally replaces a ticket. Unchanged plan fragments and tickets with unchanged dependencies can retain earlier work. The turnover stream compares separate exhibit proposals with new layouts and tickets. Locating matching bytes, tracking reads and maintaining a ranking can cost more than counting letters and sorting a short list, especially when most inputs change.
