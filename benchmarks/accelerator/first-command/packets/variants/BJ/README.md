# Planning a shipment in one pass

When each instrument family has one lot, its code indexes that lot directly. Otherwise consecutive padding cuts collapse into one price triple per family. The first cart request gives the circuit length and consumes a whole lap, saving a search and a division.

Truck releases need no cumulative table. Tracing each checkpoint prefix backward counts recent arrivals until its gates have emptied. A single repeating phase opens every gate, so waiting batches simply shift. These shortcuts rely on the generated layout, gate rules and request order.
