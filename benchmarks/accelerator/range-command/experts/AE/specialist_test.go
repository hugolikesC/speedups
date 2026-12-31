package expert

import (
	"maps"
	"math/big"
	"testing"
)

func literalSlides(n, base, rise int64) int64 {
	var score int64
	for row := int64(0); row < n; row++ {
		for start := int64(0); start <= 2*row; start++ {
			for distance := int64(0); distance <= start; distance++ {
				for step := int64(0); step < distance; step++ {
					score += (base + rise*(start-step-1)) * (step + 1)
				}
			}
		}
	}
	return score
}

func verifySlides(t *testing.T, n, base, rise int64, want *big.Int) {
	t.Helper()
	p := map[string]int64{"n": n, "base": base, "rise": rise}
	saved := maps.Clone(p)
	got := Solve(p)
	if !maps.Equal(p, saved) || got == nil || got.Cmp(want) != 0 {
		t.Fatalf("input %v, after %v, got %v, want %v", saved, p, got, want)
	}
	other := Solve(p)
	if other == nil || other == got || !maps.Equal(p, saved) {
		t.Fatalf("missing fresh independent result for %v", saved)
	}
	got.SetInt64(-1)
	if other.Cmp(want) != 0 {
		t.Fatalf("shared result storage for %v", saved)
	}
}

func TestSmallSlides(t *testing.T) {
	// For base 3 and rise 2 the first four rows add 0, 19, 189, 882.
	for n, score := range []int64{0, 0, 19, 208, 1090} {
		verifySlides(t, int64(n), 3, 2, big.NewInt(score))
	}
	for n := int64(0); n <= 10; n++ {
		for base := int64(1); base <= 12; base++ {
			for rise := int64(0); rise <= 6; rise++ {
				verifySlides(t, n, base, rise, big.NewInt(literalSlides(n, base, rise)))
			}
		}
	}
}

// The summand has degree at most two. Four nested sums with affine
// bounds give degree at most six, so seven tiny boards determine the total.
func extrapolateSlides(n, base, rise int64) *big.Int {
	var table [7]int64
	for i := range table {
		table[i] = literalSlides(int64(i), base, rise)
	}
	total := new(big.Int)
	for k := range table {
		term := new(big.Int).Binomial(n, int64(k))
		total.Add(total, term.Mul(term, big.NewInt(table[0])))
		for i := 0; i+1 < len(table)-k; i++ {
			table[i] = table[i+1] - table[i]
		}
	}
	return total
}

func TestLargeSlides(t *testing.T) {
	for _, n := range []int64{
		699, 700, 701, 702, 100_000, 1<<32 - 1, 1 << 32, 1<<32 + 1,
		999_999_999_901, 999_999_999_999, 1_000_000_000_000,
	} {
		for _, base := range []int64{1, 7, 12} {
			for rise := int64(0); rise <= 6; rise++ {
				verifySlides(t, n, base, rise, extrapolateSlides(n, base, rise))
			}
		}
	}
}
