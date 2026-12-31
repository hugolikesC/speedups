# Timber volume for a stepped display shelf

A shop builds a display from rectangular wooden blocks. Bay zero has one layer. Each successive bay adds another layer underneath. Layer zero is the top. Layer L has L + 1 rows, aligned at the front left. Row R in bay B contains B + R + 1 blocks. Each lower layer supports the entire footprint above it.

Width and depth stay fixed. The blocks gain zero to three millimetres of thickness per layer down. The sum gives solid timber volume in cubic millimetres, excluding gaps and cutting waste.

Summing row lengths gives (L + 1)(2B + L + 2)/2 blocks per layer. Write P = n(n + 1)(n + 2). Summing over layers and bays gives nP/6 blocks and a sum of layer indices of P(n − 1)(11n + 3)/120 across all blocks. The specialist combines both terms before division.

Large bay counts up to 10¹² test integer arithmetic beyond practical shelf sizes.
