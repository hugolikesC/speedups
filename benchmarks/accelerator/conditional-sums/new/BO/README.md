# Pricing timed kayak returns

A rental event releases kayaks at opening and sells timed returns to one dock. Slot zero ends after half an hour. Slot x ends after x + 1 half hours. The query totals gross receipts in cents if every available public return position sells. Each ticket includes an entry charge and a fee for every booked half hour.

A guided tour reserves some positions from its first return slot through its last, inclusive. A busy period adds a surcharge strictly between two boundary indices. These windows can overlap. A staff handover closes one slot completely, overriding both rules. Its squared distance from the slot index vanishes only at the handover.

The synthetic calculation assumes punctual returns and sufficient boats. It omits launch constraints, cancellations and unfilled positions. Extremely long schedules exercise exact integer arithmetic beyond a normal rental day.
