package expert

import "math/big"

// finish applies the remaining pair factors to a private accumulator.
func finish(value *big.Int, n, denominator int64) *big.Int {
	value.Mul(value, big.NewInt(n))
	value.Mul(value, big.NewInt(n-1))
	return value.Quo(value, big.NewInt(denominator))
}

// Solve sums shared route metres over departures on distinct lines of
// the staggered corridor, with parameters in the application's ranges.
func Solve(params map[string]int64) *big.Int {
	n := params["n"]
	if n < 2 {
		return new(big.Int)
	}
	trunk, extension := params["trunk"], params["extension"]
	runs, extra := params["runs"], params["extra"]

	if extra == 0 {
		// Every pair contributes the trunk. Each triple contributes one
		// extension, indexed by a line strictly below the shorter line.
		weight := runs * runs * (3*trunk + (n-2)*extension)
		// Weight stays below 2.44e17 overall and 8e9 on this small path.
		if n <= 32768 {
			return big.NewInt(n * (n - 1) * weight / 6)
		}
		return finish(big.NewInt(weight), n, 6)
	}

	// For a shorter line j, distance times departures has coefficients
	// u, v, 2w in the basis 1, C(j,1), C(j,2).
	u := trunk * runs
	w := extension * extra
	v := trunk*extra + extension*runs + w

	// Sum over j, multiply by departures on the longer line, and sum
	// once more. These four coefficients multiply C(n,2) through C(n,5).
	a := u * (runs + extra)
	b := v*(runs+2*extra) + 2*extra*u
	c := 2*w*(runs+3*extra) + 3*extra*v
	d := 8 * extra * w

	if n <= 1024 {
		// All terms are nonnegative. Even charging 771000 metres and
		// 3087 departures per line to every pair gives less than 4e18.
		pairs := n * (n - 1) / 2
		triples := pairs * (n - 2) / 3
		fours := triples * (n - 3) / 4
		fives := fours * (n - 4) / 5
		return big.NewInt(a*pairs + b*triples + c*fours + d*fives)
	}

	// Factor out n(n-1)/120. Since c <= 357750 and d <= 54000,
	// the innermost factor fits even at one trillion lines.
	tail := 5*c + (n-4)*d
	value := new(big.Int).Mul(big.NewInt(n-3), big.NewInt(tail))
	value.Add(value, big.NewInt(20*b))
	value.Mul(value, big.NewInt(n-2))
	value.Add(value, big.NewInt(60*a))
	return finish(value, n, 120)
}
