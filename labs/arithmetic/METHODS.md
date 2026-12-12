# Why the shortcuts are exact

The common rule is to compute an interval containing the desired real or integer value. Return an answer only when every possibility gives the same discrete result. A direct integer calculation remains available for unresolved cases. The guard sizes control cost and the frequency of fallback.

## Product order

[bounded.py](bounded.py) first handles zero and signs. For positive inputs with bit lengths summing to $n$,
$$
              2^{n-2}\le ab<2^n .
$$
Length sums differing by two or more decide the order immediately. Otherwise keep 64 leading bits of each factor. If $A=\lfloor a/2^s\rfloor$ and $\epsilon_s=[s>0]$, then
$$
  A\le a/2^s\le A+\epsilon_s .
$$
Multiplying the two lower endpoints and the two upper endpoints gives a valid interval for the product in units of $2^{s+t}$. Align the powers of two before comparing intervals. The alignment only shifts short integers, since the length sums differ by at most one and the omitted lengths are the total lengths minus the retained widths.

The second pass uses 384 bits. Exact cancellation handles a common factor. When both pairs of factors have matching long prefixes, one further identity can shorten a difficult comparison,
$$
                ab-cd=(a-c)b-c(d-b).
$$
After the common-factor checks both differences are nonzero. Opposite signs decide the result directly. Equal signs reduce to a comparison of absolute products, reversing the result when both differences are negative. The code permits this rewrite only once and can always form both products. Rational comparison applies the same calculation to $ad-cb$ and accounts for the sign of $bd$.

## Short quotient of a product

For nonzero magnitudes write $n_a,n_b,n_d$ for the three bit lengths. The positive ratio $R=|ab/d|$ satisfies $R<2^k$, where $k=n_a+n_b-n_d+1$. If $k\le0$ its signed floor is 0 or −1. For a short result, the same prefix construction gives
$$
         L/D_1\le R\le H/D_0,\qquad D_1\ge D_0>0.
$$
The factors keep up to $k+48$ bits each, with a second attempt using $k+256$. The powers of two are aligned by shifting either the numerator bounds or denominator bounds. The following checks each need one short division.

* For a positive answer take $q=\lfloor L/D_1\rfloor$. The condition $H<(q+1)D_0$ implies $q\le R<q+1$.
* For a negative answer take $q=\lfloor-L/D_1\rfloor$. The condition $-H\ge qD_0$ implies $q\le -R<q+1$. Equality at the lower endpoint is allowed.

An unresolved boundary goes to Python's ordinary signed floor expression. The fast path is skipped when the estimated answer width is more than a third of the denominator width.

## Leading product with signed shifts

[prefix.py](prefix.py) uses arithmetic right shifts, so $a/2^s=A+\alpha$ with $0\le\alpha<1$, including when $a<0$. A zero shift forces $\alpha=0$. The same holds for $B+\beta$. On the closure of the rectangle of possible $(\alpha,\beta)$, the product has extrema at corners. The signs select which corners to use. A corner at $\alpha=1$ or $\beta=1$ is excluded. A strict integral upper bound $u$ yields the integer bound $u-1$ on the floor. The helper computes both endpoint floors after the remaining shift and accepts only when they agree. The exhaustive small-box test exercises all four sign patterns.

For an inconclusive interval, a factor close to a shifted short integer can still help. Write $a=h2^s+t$ for the chosen signed residual $t$, with $s\le d$. Then
$$
 \left\lfloor ab/2^d\right\rfloor=
 \left\lfloor\frac{hb+\lfloor tb/2^s\rfloor}{2^{d-s}}\right\rfloor .
$$
The equality follows from nesting floors with a positive integer divisor. It holds for any decomposition, including negative $t$. The cost guard uses this split only when $h$ and $t$ are sufficiently short.

For nearest-even rounding at shift $d>0$, put $t=\lfloor ab/2^{d-1}\rfloor$. Then $\lfloor(t+1)/2\rfloor$ rounds up on exact half ties. The only ties needing correction are those for which $t\equiv1\pmod4$, because the lower neighbor is even. For odd $t$ the tie is exact when the product is divisible by $2^{d-1}$. This is decided by adding the two trailing-zero counts. The argument includes negative products.

## Binary scaled division

[ratios.py](ratios.py) uses the positive magnitude $U=|a|2^s$, possibly fractional, and $B=|b|$. Set $n=\operatorname{bits}(B)$, $h=\operatorname{bits}(|a|)+s-n+1$ and $d=n-h-16$. Consider the prefix path with $h,d>0$. Put $u=\lfloor U/2^d\rfloor$, $v=\lfloor B/2^d\rfloor$, and $u=qv+r$. Since $u<2^{2h+15}$ and $v\ge2^{h+15}$, we have $q<2^h\le v$, so
$$
             q-1 < u/(v+1) \le U/B < (u+1)/v \le q+1 .
$$
Indeed $u-(q-1)(v+1)=v-q+1+r>0$. If $r\ge q$, then $U/B>q$ for positive $U$, using $B/2^d<v+1$. Otherwise a single exact comparison with $qB$ determines which side of $q$ contains the answer. Taking the negative sign into account preserves floor semantics.

For quotient and remainder the trial signed quotient is either the true floor or one greater. Compute the exact residual and correct once if its nonzero sign differs from the divisor. For nearest rounding, apply the trial to twice the magnitude. An even trial leaves the original magnitude strictly within one half of that even trial divided by two. An odd trial requires the comparison with the corresponding half integer. Equality selects the even neighbor.

## Many quotients with a common denominator

[quotient_batch.py](quotient_batch.py) shares a reciprocal across one batch. Write $L$ for the largest numerator bit length, $X>0$ for one magnitude, $n=\operatorname{bits}(B)$ and $h=L+s-n+1$. Then $F=X2^s/B<2^h$. For the reciprocal path $h>0$, take $g=16$, $p=h+g+2$, $d=\max(0,L-p)$ and $e=\max(0,n-p-1)$. Round $X$ down to $X_0$ at a multiple of $2^d$. Round $B$ up to $D=v2^e$ with $v=\lfloor B/2^e\rfloor+[e>0]$. Define
$$
 T=2^{L+s+g+2},\quad R=\left\lfloor\frac{T/2^e-1}{v}\right\rfloor,
 \quad Y=\left\lfloor\frac{X_0R}{2^{L+2}}\right\rfloor.
$$
Subtracting one in the numerator gives $0<T/D-R\le1$, including exact divisibility, and $R<2^p$. The loss from rounding the denominator is below $2^{h+g+e-n+1}=1/4$ if $e>0$, and zero otherwise. The reciprocal error contributes at most $X/2^{L+2}<1/4$. Numerator truncation contributes less than $2^{d+p-L-2}=1/4$ if $d>0$, and zero otherwise. Flooring adds less than one. Hence
$$
                    Y < F2^g < Y+7/4.
$$
With $q=Y\gg g$, all but an all-ones suffix of $g$ bits imply $q<F<q+1$. For that last suffix $q<F<q+2$ and comparing with $q+1$ resolves either sign, including equality.

## Stable rational ordering

[ranking.py](ranking.py) constructs an integer key for each nonzero ratio $r$. For $d=\operatorname{bits}(|a|)-\operatorname{bits}(|b|)$,
$$
              2^{d-1}<|a/b|<2^{d+1}.
$$
Compute $t=\lfloor |a/b|2^{96-d}\rfloor$ by scaled division. If $t<2^{96}$, use exponent $e=d-1$ and significand $t$. Otherwise use exponent $e=d$ and significand $\lfloor t/2\rfloor$. In both cases the significand is exactly $\lfloor |r|2^{95-e}\rfloor$ and lies in $[2^{95},2^{96})$. The resulting magnitude key is monotone. The sign separates negative, zero and positive values. Negating both magnitude fields reverses the order for negative values. The code sorts equal-key groups with exact rational comparison. Both passes are stable in either direction, so equal fractions keep their input order.

## Modular summaries

For $N=2^b$ let $r=|ab|\bmod N$ and $D=\min(r,N-r)$. Reducing the operand magnitudes modulo $N$ preserves $D$. The top bits of the signed residue also require the sign of the product.

[modular.py](modular.py) reads a band of the product near the $b$-bit boundary. With $g=128$, let a block $x_i$ of width $w$ represent part of one operand shifted left by $i$. To approximate $x_i2^iY/2^{b-g}$ modulo $2^g$, use the bits of $Y$ from $\max(0,b-i-w-g)$ through $b-i-1$. All higher bits are multiples of the modulus in these units. All lower bits together contribute less than one unit because $x_i<2^w$. Flooring the retained part costs less than another unit. Byte alignment is obtained by scaling $Y$ and the modulus by the same small power of two.

The sum of $h$ block contributions has a one-sided error below $2h$. The implementation rejects an interval crossing a wrap or midpoint and reflects the remaining interval when appropriate. In units of $2^s$, both endpoints must share a bit length $m\ge64$ and their leading 64 bits. The actual length is $s+m$, and every interior value has the same leading word. The low word follows from the low operand words and the reflection sign. An exact short-prefix path handles products already close to fitting in the requested modulus. For a threshold $T$, put $p=\lfloor(T-1)/2^s\rfloor$. The scaled interval $[l,u]$ proves acceptance if $p<l$ and rejection if $p\ge u$. Otherwise the exact distance decides. For signed high bits the reflected intervals are shifted with the appropriate sign.

A smaller modulus can settle loose thresholds before the full band is read. Write $D_j$ for the distance to the nearest multiple of $2^j$ and $H=2^{b-1}$. For $k<b$, the even and odd multiples of $H$ both belong to $2^k\mathbb Z$. Thus $D_k\le D_b$ and $D_k\le H-D_b$. A lower bound $D_k\ge T$ accepts. A lower bound $D_k\ge H-T+1$ rejects. The code tries this when $k$ can be less than half the modulus width. For $k\le1024$ the low product is exact. If this product vanishes modulo $2^k$, the sum of the two trailing-zero counts decides whether $D_b$ equals zero, $H$, or stays at least $2^k$ from both. A larger $k$ uses a reduced band instead.

[modular_words.c](modular_words.c) implements a separate three-diagonal interval with base $B=2^{64}$. It includes a direct bound for all omitted products in its header comment. The Python entry point keeps exact fallback for carries, midpoint ambiguity or disagreement of the endpoint words.

## Native GMP projection

[high_product.h](high_product.h) takes the signed floor after a bit shift $d\ge128$. Let $B=2^{64}$. For absolute inputs with $x,y$ limbs, after removing trivial cases put
$$
 t=\lfloor d/64\rfloor-2,\quad k=x+y-t,\quad u=\min(k,x),\quad v=\min(k,y).
$$
Take the high $u,v$ limbs of the operands to obtain $A,C$. Then
$$
   |a|/B^{x-u}=A+\alpha,\qquad |b|/B^{y-v}=C+\beta,
     \qquad 0\le\alpha,\beta<1.
$$
The first tail is zero if $u=x$, the second if $v=y$. In units of $B^t$ the exact product magnitude is
$$
       \frac{AC+\alpha(C+\beta)+\beta A}{B^{u+v-k}}.
$$
When the first tail may be nonzero, $u=k$ so its whole contribution is below one. The same holds for the second. Hence the integer part differs from $\lfloor AC/B^{u+v-k}\rfloor$ by at most the number of truncated operands, either one or two. If the two guard words or a further partial word can absorb that carry, the answer is unique.

When the coarse test fails, the strict upper endpoint gives a tighter bound on $\lfloor(A+\alpha)(C+\beta)\rfloor$. With both operands truncated the maximum is at most $AC+A+C$. With only $A$ truncated it is at most $AC+C-1$, and symmetrically for $C$. The implementation adds the correction to just the discarded $u+v-k+2$ words. Every prefix being added has exactly $u+v-k$ words. For a single tail, subtracting one first cannot borrow beyond these words because the top guard word is all ones. If no carry reaches a higher word, the answer is certified. With no truncation, or with a remaining carry ambiguity, the code uses the ordinary calculation.

For a negative product the floor must go one unit lower exactly when some discarded bit was set. The sum of the operands' trailing-zero counts decides this without the full product. The C test covers in-place output, squares, signed inputs, forced carry ambiguity, zero and overshifts. The header falls back to `mpz_mul` and `mpz_fdiv_q_2exp` when a projection would be unsuitable.
