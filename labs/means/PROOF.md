# Error and convergence of the fixed-point AGM

The task is to enclose the limit of the two real iterates
\(a'=(a+b)/2\), \(b'=\sqrt{ab}\). Both lie between the old endpoints.
The difference shrinks by at least a factor two each step, since the
geometric mean is at least the smaller input. Thus both converge to the
same number, which remains between each successive pair.

Take \(2048\le N\le 2^{30}\) divisible by 256, and set
\(S=2^N\), \(W=2^{N/4}\), \(B=W^2\). A state \((u,v,e)\) stores
integers representing \((u/S,v/(S2^e))\). Initially \(S/2\le u,v<S\)
and \(0\le e\le2^{30}\). One update sets

\[
 u'=\lfloor(u+\lfloor v/2^e\rfloor)/2\rfloor,\quad
 Z=uv/2^{e\bmod 2},\quad
 v'\simeq\sqrt Z,\qquad e'=\lfloor e/2\rfloor .
\]

If \(e'=1\), replace \(v'\) by \(\lfloor v'/2\rfloor\) and set
\(e'=0\). This folds the last scale bit into the second mantissa. It
happens at most once and must be recorded before saving the pair.
Computing \(u'\) needs only a shift bounded by the array length. When
\(e\ge N\) the shifted term is zero. The low bit of the exponent is still
required in the geometric update. All bounds below are in integer
mantissa units unless explicitly scaled.

## The two four-digit products agree

Write \(u=\sum_{i=0}^3 u_iW^i\) and likewise for \(v\). Form

\[
 P=\sum_{i+j\ge4}u_iv_jW^{i+j-4}
       +\sum_{i+j=3}\lfloor u_iv_j/W\rfloor.
\]

Six omitted products each contribute less than one, and each of the four
floors loses less than one. Thus \(0\le uv/S-P<10\). Ten products
suffice directly. The nine-product version reuses the two diagonals in

\[
 u_3v_2+u_2v_3=u_3v_3+u_2v_2-(u_3-u_2)(v_3-v_2).
\]

The differences each fit in a single digit in magnitude, and their
signs determine the sign of the correction. The four separate floors
remain unchanged. Intermediate arithmetic modulo \(S\) is exact for the
final value because \(0\le P<S\).

If \(e\) is odd, replace \(P\) by \(\lfloor P/2\rfloor\), so in either
case \(0\le Z/S-P<10\). Within the checked domain \(u,v\ge S2^{-40}\)
we have \(Z\ge S^2 2^{-81}\), \(P\ge S2^{-82}\), and

\[
 |\sqrt Z-B\sqrt P|
 \le \frac{10S}{\sqrt Z+B\sqrt P}<10\cdot 2^{41}.
\]

## Quarter-size root and corrections

Write \(P=AW^2+H_1W+H_0\) with two low digits. Compute
\(x=\lfloor\sqrt A\rfloor\ge W2^{-41}\), so
\(\delta=\sqrt P-xW\) lies in \([0,W)\). The first division gives

\[
 w_0=\left\lfloor\frac{(A-x^2)W+H_1}{2x}\right\rfloor
 =\left\lfloor\delta+\frac{\delta^2-H_0}{2xW}\right\rfloor .
\]

The perturbation lies between \(-1\) and \(2^{40}\). Taking
\(w=\max(0,w_0-2^{42})\), \(s=xW+w\) ensures
\(0\le\sqrt P-s<2^{42}+2\). For the exact remainder \(r=P-s^2\),
reuse the first division remainder, add back \(2x(w_0-w)\), append
\(H_0\) as a low digit, and subtract \(w^2\).

The Newton correction \(sB+rB/(2s)\) exceeds or equals \(B\sqrt P\).
Its overshoot is \(B(\sqrt P-s)^2/(2s)<2^{128}\), since
\(s\ge B2^{-41}\). To approximate the correction with narrow
divisions, write \(2s=d_1W+d_0\), \(0\le d_0<W\).
In particular \(d_1\ge W2^{-41}\). Compute

\[
 q_1=\lfloor r/d_1\rfloor,\quad
 z=(r-q_1d_1)W-q_1d_0,\quad q_0=\operatorname{trunc}(z/d_1).
\]

Here \(d_1\ge s/W\) and \(r/s<2^{44}\), so \(0\le q_1<2^{46}W\)
and \(|z|<2^{47}B\). The implementation checks these size bounds.
The exact correction after subtracting \(q_1W\) is \(zW/(2s)\).
Using \(q_0\) instead incurs error at most

\[
 1+\frac{|z|d_0}{d_1\cdot 2s}<2^{131}.
\]

In total, the integer \(sB+q_1W+q_0\) differs from \(\sqrt Z\) by
less than \(2^{134}\). Saturation to \(S-1\) cannot increase that
error, because \(\sqrt Z\le S-1\). The full-product reference computes
\(\lfloor\sqrt{\lfloor Z\rfloor}\rfloor=\lfloor\sqrt Z\rfloor\)
and so satisfies the same bound.

## Magnitude and stopping

Both new mantissas have local absolute error less than \(2^{135}\)
including the possible final halving. While \(e>0\), the smaller
mantissa drops by at most a factor two and this additive error per round,
plus one extra possible halving. There are at most 31 rounds with
positive exponent. Once \(e=0\), the minimum decreases by at most the
additive error. Through round 160 the minimum is therefore at least

\[
 S2^{-33}-160\cdot 2^{135}>m=S2^{-34}.
\]

Induction justifies the guarded domain used for the root estimate. Both
mantissas stay below \(S\). Once \(e=0\), put \(d=|u-v|\). The exact
gap \((\sqrt u-\sqrt v)^2/2\), together with the rounding bounds, gives

\[
 d'\le\min(d/2, d^2/(8m))+2^{135}.
\]

After another 40 rounds \(d/m<2^{-5}\). If the quadratic term is below
\(2^{135}\), the next gap is below \(2^{136}\). Otherwise
\(d'/m\le(d/m)^2/4\). At most 31 such squarings give a gap below
\(2^{192}\) even at the maximum width. Thus the 160-round limit leaves
ample room.

## The returned interval

A single update's local error relative to its ideal output is below
\(\epsilon=2^{176}/S\), by the minimum bound above. The scale shift is
common to the actual and exact second outputs. Monotonicity and
homogeneity propagate a shared multiplicative enclosure. Each observed
coordinate after \(i\) rounds lies between \((1-\epsilon)^i\) and
\((1+\epsilon)^i\) times the corresponding exact coordinate. For
\(i\le160\) the relative deviation is below \(2^{185}/S\), using
\((1+\epsilon)^i\le1/(1-i\epsilon)\). The exact coordinates are at
most one. At the stopping test \(e=0\) and \(|u-v|<2^{192}\), so the
real limit lies within \((2^{185}+2^{192})/S<2^{194}/S\) of \(u/S\).

Dropping 256 or more bits yields at most two possible adjacent floors.
The controller computes both endpoint floors by integer shifts.
Certification requires the endpoints to agree. For integer inputs
\(a\ge b>0\), let \(t\) and \(j\) be their bit lengths. Set
\(u=a2^{N-t}\), \(v=b2^{N-j}\), \(e=t-j\). The represented pair is
\((a/2^t,b/2^t)\). By homogeneity, returning the endpoint floors after
dropping \(N-t-p\ge256\) bits encloses \(\lfloor2^p\operatorname{AGM}(a,b)\rfloor\).
