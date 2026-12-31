# Auditing framed canvas margins

An art shop lists each canvas at one price with a frame and contrasting trim. It wants to check margins across every eligible offer.

A canvas row gives width and height in centimetres, a size code and the selling price less print cost. A frame row gives opening code, colour, frame cost and mounting fee. Both codes equal 1000 times width plus height. Trim rows hold item number, colour, price per centimetre and fitting fee. All money is in cents.

Each offer requires an exact fit without rotation and a trim colour different from the frame. Subtract both frame charges, the fitting fee and one perimeter of trim. The result sums margins across offers, including losses. Duplicate rows represent distinct listings. It assumes one sale of each combination and ignores cutting waste and stock depletion.
