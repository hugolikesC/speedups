# Counting retained image bytes without drawing each border

Each step increases width by 16 pixels and height by 24. Multiplying the new dimensions adds precisely the area charged by the assignment. The difference between the pixel counter and the width times height therefore stays constant. This matters for arbitrary starting states where the pixel counter may already disagree with the dimensions.

Write w, h and p for the initial width, height and pixel count. After j steps the count is p + aj + 384j², where a equals 24w + 16h. Each retained copy costs four bytes per pixel. The first charge uses j equal to one because the counter updates before storage is charged.

Summing the linear and squared indices from one through t yields t times the quantity 4p + (t + 1)(2a + 512t + 256). Adding that to the initial storage preserves any existing balance.

The formula uses a fixed number of integer operations. Their cost grows with operand size. Changing the margins, copy policy or update order requires a new derivation.
