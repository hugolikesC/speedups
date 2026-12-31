# Estimating exhibition sign backing mass

A print shop wants the average backing mass for a complete exhibition. It has a schedule of signs, border measurements from previous orders and samples of board stock. Each combination of border and stock applies to the whole schedule. Repeated samples carry their original frequency.

Each sign row gives a format code, printed width and height in millimetres, and copy count. Border rows give extra millimetres on the left, right, top and bottom. Board rows give material family, thickness in millimetres, and nominal and measured grams per square metre.

Multiplying cut area in square millimetres by measured grams per square metre gives micrograms. The query returns the total across all scenarios. Dividing by the number of border and board pairs gives the mean order mass.

The synthetic model assumes independent choices and unlimited sheet sizes. It excludes offcuts, ink, adhesive and fixings.
