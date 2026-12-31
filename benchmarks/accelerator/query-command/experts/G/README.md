# Squared size gaps between sibling documents

Pair every left document with every right document in the same directory. Sum the squared size differences, keeping duplicate rows and both orders of a self-join.

Up to 64 pairs are checked directly. Otherwise the smaller input supplies each directory’s count n, sum S and sum of squares Q. A matching size x contributes (nx − 2S)x + Q. When both directory and size sequences agree, each row contributes twice its gap sum against earlier rows. Self-pairs contribute zero.

Compact directory ranges use an array. Sparse keys map to array positions. Expected time is linear in the combined row count and storage is linear in the smaller count.

Sizes have magnitude at most 10⁶, so each squared gap is at most 4 × 10¹². Direct sums stay below 2⁴⁸. With n ≤ 16,384, even doubled contributions and their intermediate products stay within 8n × 10¹², below 2⁵⁷. Transferring the subtotal to arbitrary precision at 2⁶² leaves room for each addition.
