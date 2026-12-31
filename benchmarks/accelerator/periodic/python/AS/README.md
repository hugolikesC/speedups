# Skipping complete periods after exact cancellations

Split the ticks into complete periods and a prefix. Short runs execute directly. For longer runs, compose simultaneous updates in order, saving the prefix to apply last. If a composed prefix erases every input, restart at its latest occurrence.

When each resulting row reads at most one field, follow its dependencies backwards. Each cycle reduces to a scalar affine update. A geometric sum repeats it, with direct rules for translations, resets and sign changes.

Otherwise inspect at most d+1 periods for d fields. Every positive-order forward difference evolves under the same linear map because offsets cancel. Equal difference vectors therefore stay equal. If order k repeats after p periods, the displacement over p periods has zero kth difference. Sum its Newton polynomial along the required residue class using binomial coefficients.

Long cycles can escape detection. Binary squaring handles the remaining periods. For s steps per period and q periods, the worst case takes O(d³(s + log(q+1))) arithmetic operations and O(d³) temporary integers. Large integers increase costs.
