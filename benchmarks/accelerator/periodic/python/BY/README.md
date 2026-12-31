# Summing changes over complete cycles

For one schedule cycle write F(x) = Ax + b. The first change is v = F(x) − x. Consecutive changes are v, Av, A²v and so on because subtracting two trajectories cancels every offset. Each multiplication by A runs the original steps in order with offsets omitted. After summing complete cycles, the solver runs the remaining prefix normally.

Repeated changes give repeating blocks of increments. Equal consecutive second differences imply constant acceleration. If a higher difference vanishes, applying A keeps it zero, so integer interpolation recovers polynomial growth.

Otherwise d + 1 changes in dimension d guarantee a linear dependence. Integer elimination finds the first relation. Applying A preserves it, so the solver can reduce every higher power and double a geometric sum one binary digit at a time.

Short runs use direct updates. With p steps per cycle and n cycles, worst-case arithmetic work is O(pd³ + d² log(n + 1)) with O(d²) extra integers. Large elimination coefficients can raise the cost per operation.
