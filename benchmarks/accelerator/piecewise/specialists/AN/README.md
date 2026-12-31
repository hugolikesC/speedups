# Energy for a shrinking LED backdrop

The generated backdrop starts n rows high. Its width exceeds its height by e throughout. Heights 1 through h therefore contribute h(h+1)(2h+1+3e)/6 lit tiles in total, by summing squares and integers. Each cue lasts one second. Compute joules at full brightness, then subtract the energy saved by dimming the shortest heights.

Write the controller test as x²−bx+c > 0. Since b = 2n+e, the quantity b−2x stays positive. Completing the square shows that two controllers run exactly when b−2x exceeds the integer square root of b²−4c. Counting those cues excludes equality.

This constant number of arithmetic operations assumes the generated geometry and switching rules. Small checks use the cue loop and literal expression. Large checks locate switches by binary search and sum quadratic pieces by finite differences. Constructed rectangles test exact capacity and neighboring sizes through 10¹⁵ cues.
