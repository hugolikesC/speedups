# Following signed copies through a repeating schedule

Short runs use simultaneous updates. For longer runs, a row that copies or negates one field and adds an offset can be represented by a link. A reset ends the chain. When every row qualifies, the engine combines links for one period and the residual prefix. It traces each output backwards. Revisiting a field with the same sign repeats a displacement. With opposite signs, two turns cancel. Each output visits at most twice the field count.

For mixed rows, let F denote one period. Suppose k periods move x by h. If F moves x and x+h by equal amounts, its linear part fixes h. Every k periods therefore add h. The engine tries four such lengths before using binary matrix powers with logarithmic dependence on the period count.

Sixteen products of operands bounded by 2²⁹ plus one such offset fit in signed 64 bits. Larger entries require individual checks. An oversized intermediate can force a decline even when the answer fits.
