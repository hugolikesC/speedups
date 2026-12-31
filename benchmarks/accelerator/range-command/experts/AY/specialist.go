// Package expert sums the inertia of point masses on centered turntable tiers.
package expert

import "math/big"

// Solve returns the total in gram square millimetres for the given layout.
func Solve(params map[string]int64) *big.Int {
	n, mass := params["n"], params["mass"]
	pitch, front, tread := params["pitch"], params["front"], params["tread"]

	// Six times the total, before mass, is n times the cubic
	// ((a*n + 4*b)*n + c)*n - b.
	a := pitch*pitch + 3*tread*tread
	b := tread * (2*front - tread)
	c := 6*front*(front-tread) - pitch*pitch
	lead := a*n + 4*b // magnitude below 1.06e17 even at one trillion tiers

	out := new(big.Int)
	var term big.Int
	if n <= 1<<15 {
		// |a| < 2^17, |b| < 2^17 and |c| < 2^20 keep the cubic in int64.
		cubic := (lead*n+c)*n - b
		if n <= 1<<10 {
			// |n*cubic| < 2^58 and mass <= 180. Divide before scaling.
			return out.SetInt64(n * cubic / 6 * mass)
		}
		out.SetInt64(cubic)
	} else {
		x := big.NewInt(n)
		out.Mul(x, big.NewInt(lead))
		out.Add(out, term.SetInt64(c))
		out.Mul(out, x)
		out.Sub(out, term.SetInt64(b))
	}

	scale := n * mass
	if scale%6 == 0 {
		return out.Mul(out, term.SetInt64(scale/6))
	}
	out.Mul(out, term.SetInt64(scale))
	return out.Quo(out, term.SetInt64(6))
}
