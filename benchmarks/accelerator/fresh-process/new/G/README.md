# Inspecting paint masks

A photo editor checks an eight-bit selection mask one scanline at a time. The seed sets a target aspect ratio of one, two or three to one. Six to fifteen circular brush dabs have opaque centers and feathered edges. Overlaps keep the highest opacity. The last row may be incomplete.

Each inspection spans half to all of its first row and continues down three to twelve rows, clipped at the buffer end. Equal chances select transparent runs, opaque runs or a sample from the first row. Run lengths are powers of two. Searches count overlapping matches. This model omits color channels, row padding and brush pressure.
