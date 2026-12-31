# Reading affine assignments with one integer per variable

The reader uses Python's syntax tree to identify assignments and arithmetic. It gives the initial variables distinct powers of 2³² in the requested column order. The units position represents the constant. This lets a short block use one Python integer per variable without allocating a coefficient vector at every operator.

Substitution preserves addition, subtraction and multiplication by a constant. Intermediate terms may spill into neighbouring positions and cancel. Keeping the complete integer until the end preserves those cancellations. A parallel assignment computes all its values before updating any target. Later lines see the updated values.

Each final coefficient lies between negative and positive one million. Adding 2³¹ in every position therefore yields separate unsigned digits without carries. Flipping each high bit gives the signed 32-bit representation that the reader unpacks into rows.

This method assumes the stated grammar and coefficient bounds. The reader never runs the supplied block and retains no plan between calls.
