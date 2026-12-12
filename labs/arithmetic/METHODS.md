# Why the shortcuts are exact

The common rule is to compute an interval containing the desired real or integer value. Return an answer only when every possibility gives the same discrete result. A direct integer calculation remains available for unresolved cases. The guard sizes control cost and the frequency of fallback.

## Product order

[bounded.py](bounded.py) first handles zero and signs. For positive inputs with bit lengths summing to \(n\),
\[
              2^{n-2}\le ab<2^n .
\]
Length sums differing by two or more decide the order immediately. Otherwise keep 64 leading bits of each factor. If \(A=\lfloor a/2^s\rfloor\) and \(\epsilon_s=[s>0]\), then
\[
  A\le a/2^s\le A+\epsilon_s .
\]
Multiplying the two lower endpoints and the two upper endpoints gives a valid interval for the product in units of \(2^{s+t}\). Align the powers of two before comparing intervals. The alignment only shifts short integers, since the length sums differ by at most one and the omitted lengths are the total lengths minus the retained widths.

The second pass uses 384 bits. Exact cancellation handles a common factor. When both pairs of factors have matching long prefixes, one further identity can shorten a difficult comparison,
\[
                ab-cd=(a-c)b-c(d-b).
\]
After the common-factor checks both differences are nonzero. Opposite signs decide the result directly. Equal signs reduce to a comparison of absolute products, reversing the result when both differences are negative. The code permits this rewrite only once and can always form both products. Rational comparison applies the same calculation to \(ad-cb\) and accounts for the sign of \(bd\).

## Short quotient of a product

For nonzero magnitudes write \(n_a,n_b,n_d\) for the three bit lengths. The positive ratio \(R=|ab/d|\) satisfies \(R<2^k\), where \(k=n_a+n_b-n_d+1\). If \(k\le0\) its signed floor is 0 or −1. For a short result, the same prefix construction gives
\[
         L/D_1\le R\le H/D_0,\qquad D_1\ge D_0>0.
\]
The factors keep up to \(k+48\) bits each, with a second attempt using \(k+256\). The powers of two are aligned by shifting either the numerator bounds or denominator bounds. The following checks each need one short division.

* For a positive answer take \(q=\lfloor L/D_1\rfloor\). The condition \(H<(q+1)D_0\) implies \(q\le R<q+1\).
* For a negative answer take \(q=\lfloor-L/D_1\rfloor\). The condition \(-H\ge qD_0\) implies \(q\le -R<q+1\). Equality at the lower endpoint is allowed.

An unresolved boundary goes to Python's ordinary signed floor expression. The fast path is skipped when the estimated answer width is more than a third of the denominator width.

## Leading product with signed shifts

[prefix.py](prefix.py) uses arithmetic right shifts, so \(a/2^s=A+\alpha\) with \(0\le\alpha<1\), including when \(a<0\). A zero shift forces \(\alpha=0\). The same holds for \(B+\beta\). The rectangular domain of \((\alpha,\beta)\) has its product extrema at corners, with the appropriate sides selected by the two signs. A strict integral upper bound \(u\) yields the integer bound \(u-1\) on the floor. The helper computes both endpoint floors after the remaining shift and accepts only when they agree. The exhaustive small-box test exercises all four sign patterns.

For an inconclusive interval, a factor close to a shifted short integer can still help. Write \(a=h2^s+t\) for the chosen signed residual \(t\), with \(s\le d\). Then
\[
 \left\lfloor ab/2^d\right\rfloor=
 \left\lfloor\frac{hb+\lfloor tb/2^s\rfloor}{2^{d-s}}\right\rfloor .
\]
The equality follows from nesting floors with a positive integer divisor. It holds for any decomposition, including negative \(t\). The cost guard uses this split only when \(h\) and \(t\) are sufficiently short.

## Binary scaled division

[ratios.py](ratios.py) uses the positive magnitude \(U=|a|2^s\), possibly fractional, and \(B=|b|\). Choose an aligned drop \(d>0\). Put \(u=\lfloor U/2^d\rfloor\), \(v=\lfloor B/2^d\rfloor\), and \(u=qv+r\). The retained width ensures \(q\le v\), so
\[
             q-1 < u/(v+1) \le U/B < (u+1)/v \le q+1 .
\]
Indeed \(u-(q-1)(v+1)=v-q+1+r>0\). If \(r\ge q\), then \(U/B>q\) for positive \(U\), using \(B/2^d<v+1\). Otherwise a single exact comparison with \(qB\) determines which side of \(q\) contains the answer. Taking the negative sign into account preserves floor semantics.

For quotient and remainder the trial signed quotient is either the true floor or one greater. Compute the exact residual and correct once if its nonzero sign differs from the divisor. For nearest rounding, apply the trial to twice the magnitude. An even trial leaves the original magnitude strictly within one half of that even trial divided by two. An odd trial requires the comparison with the corresponding half integer. Equality selects the even neighbor.

## Stable rational ordering

[ranking.py](ranking.py) constructs an integer key for each nonzero ratio \(r\). For \(d=\operatorname{bits}(|a|)-\operatorname{bits}(|b|)\),
\[
              2^{d-1}<|a/b|<2^{d+1}.
\]
Compute \(t=\lfloor |a/b|2^{96-d}\rfloor\) by scaled division. If \(t<2^{96}\), use exponent \(e=d-1\) and significand \(t\). Otherwise use exponent \(e=d\) and significand \(\lfloor t/2\rfloor\). In both cases the significand is exactly \(\lfloor |r|2^{95-e}\rfloor\) and lies in \([2^{95},2^{96})\). The resulting magnitude key is monotone. The sign separates negative, zero and positive values. Negating both magnitude fields reverses the order for negative values. The code sorts equal-key groups with exact rational comparison. Both passes are stable in either direction, so equal fractions keep their input order.

## Modular summaries

For \(N=2^b\) let \(r=|ab|\bmod N\) and \(D=\min(r,N-r)\). Reducing the operand magnitudes modulo \(N\) preserves \(D\). The top bits of the signed residue also require the sign of the product.

[modular.py](modular.py) reads a band of the product near the \(b\)-bit boundary. With \(g=128\), let a block \(x_i\) of width \(w\) represent part of one operand shifted left by \(i\). To approximate \(x_i2^iY/2^{b-g}\) modulo \(2^g\), use the bits of \(Y\) from \(\max(0,b-i-w-g)\) through \(b-i-1\). All higher bits are multiples of the modulus in these units. All lower bits together contribute less than one unit because \(x_i<2^w\). Flooring the retained part costs less than another unit. Byte alignment is obtained by scaling \(Y\) and the modulus by the same small power of two.

The sum of \(h\) block contributions has a one-sided error below \(2h\). The implementation rejects an interval crossing a wrap or midpoint and reflects the remaining interval when appropriate. If the bit length and leading word agree at the endpoints, every interior value has the same fields. The low word follows from the low operand words and the reflection sign. An exact short-prefix path handles products already close to fitting in the requested modulus. For a threshold \(T\), the comparison uses the scaled floor of \(T-1\), preserving acceptance at equality. For signed high bits the reflected intervals are shifted with the appropriate sign.

[modular_words.c](modular_words.c) implements a separate three-diagonal interval with base \(B=2^{64}\). It includes a direct bound for all omitted products in its header comment. The Python entry point keeps exact fallback for carries, midpoint ambiguity or disagreement of the endpoint words.

## Native GMP projection

[high_product.h](high_product.h) takes the signed floor after a bit shift \(d\ge128\). Let \(B=2^{64}\). For absolute inputs with \(x,y\) limbs, after removing trivial cases put
\[
 t=\lfloor d/64\rfloor-2,\quad k=x+y-t,\quad u=\min(k,x),\quad v=\min(k,y).
\]
Take the high \(u,v\) limbs of the operands to obtain \(A,C\). Then
\[
   |a|/B^{x-u}=A+\alpha,\qquad |b|/B^{y-v}=C+\beta,
     \qquad 0\le\alpha,\beta<1.
\]
The first tail is zero if \(u=x\), the second if \(v=y\). In units of \(B^t\) the exact product magnitude is
\[
       \frac{AC+\alpha(C+\beta)+\beta A}{B^{u+v-k}}.
\]
When the first tail may be nonzero, \(u=k\) so its whole contribution is below one. The same holds for the second. Hence the integer part differs from \(\lfloor AC/B^{u+v-k}\rfloor\) by at most the number of truncated operands, either one or two. If the next two low words can absorb that carry, the remaining shift of at least 128 bits makes the answer unique.

For a negative product the floor must go one unit lower exactly when some discarded bit was set. The sum of the operands' trailing-zero counts decides this without the full product. The C test covers in-place output, squares, signed inputs, forced carry ambiguity, zero and overshifts. The header falls back to `mpz_mul` and `mpz_fdiv_q_2exp` when a projection would be unsuitable.
