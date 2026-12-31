# Four estimates for stepped shelving

The solver uses the workshop’s fixed formulas. It groups ordered units by the five possible model numbers, then charges each fitting once against its group. For edge tape, the triangular layout contains n(n+1)/2 shelves. The sum of column indices is n(n−1)(n+1)/3, twice the sum of tier indices. Substitution gives one integer calculation in millimetres.

Transfers conserve waiting kits plus finished stock. Whole schedule periods therefore contribute only intake minus shipments to this total. Working backwards tracks the final destination of each still-waiting batch. Every first shift advances all stations, so at most four periods can affect the queues. Subtracting those queues recovers signed stock.

The opening trolley request specifies one complete numbered circuit from stop zero. Prefix sums give the seconds for any rotation and full laps. Only short inbound aisles require individual moves. These shortcuts assume the supplied routing and shift rules.
