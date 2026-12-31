# Squared buzzer skew from seat gaps

The specialist assumes the generator’s three strictly ordered seats. It reads the row length n from the outer bound and the delay constants from the first copy of the lag expression. A row shorter than three seats contributes zero.

Let x and y be the two positive distances to the controller. Across all C(n,3) triples, the sum of x−1 is C(n,4). Choosing four seats fixes the extra seat inside the left gap. Likewise the sums of C(x−1,2) and (x−1)(y−1) both equal C(n,5). The two extra seats lie either inside one gap or one in each.

By symmetry the mean of either distance is (n+1)/4. Its mean square is (n+1)(2n−1)/20 and the mean product is (n+1)(n+2)/20. With device delay difference b and relay delays p and q, the lag is b + px − qy. Expanding its square with these moments gives the integer formula. It uses a fixed number of operations and divides only after multiplying by the triple count.
