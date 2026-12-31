# Skipping repeated affine updates

Run short requests directly. When each field copies one signed input plus an offset or resets, follow its dependencies through a period. A cycle adds a fixed offset or reflects its input. A reflection cancels after two turns.

Otherwise let L be the linear part of a period and v the first state change. The remaining change starts at R(q, 0, v) for q periods. Define R(r, k, v) as the sum of C(r−1−j, k) Lʲv over 0 ≤ j < r−k, where C denotes a binomial coefficient.

Removing the first term contributes C(r−1, k)v and leaves R(r−1, k, Lv). Pascal’s identity alternatively gives C(r, k+1)v plus R(r, k+1, Lv−v). Prefer the vector with more zeros. For d ≥ 4, one or two active coordinates use only their corresponding columns.

After bounded attempts, including a retry on paired periods, unresolved cases use repeated squaring. Apply leftover steps in order. Dense oscillations can waste probe work. Worst-case integer operation count is O((p + log(q+1))d³) for period p and dimension d. Extra storage is O(d² + p).
