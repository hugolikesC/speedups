# Four calculations for an orchestra shipment

The solver uses the fixed venue formulas and preserves batch order. It adds strip counts and allowances by case family before calculating each lot’s padding length in centimetres. This works by distributivity and assumes padding rows grouped by increasing family code.

In a triangular layout the row indices sum to twice the bay indices. There are n(n+1)/2 bays and the bay indices sum to n(n+1)(n−1)/6. These totals give the round-trip distance without visiting each bay.

For transfers, count all cases from the truck through each checkpoint. A closed gate preserves this count. An open gate copies the preceding checkpoint’s count from one tick earlier. Trace backwards to the initial state or truck, whose releases repeat. Each gate opens within one period.

Cart queries follow side rooms individually. The main circuit uses cumulative departure seconds and whole laps. This relies on consecutive stop numbers and a return to the dock.
