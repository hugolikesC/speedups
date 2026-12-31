package expert

import (
	"maps"
	"math/big"
	"testing"
)

// Count both sets of panels and remove one thickness per crossing.
// The test calls this only for n <= 11.
func panels(p map[string]int64, n int64) int64 {
	c, t := p["cell"], p["thickness"]
	var total int64
	for a := int64(1); a <= n; a++ {
		for b := int64(1); b <= a; b++ {
			length := a*((b+1)*c+b*t) + b*((a+1)*c+a*t) - a*b*t
			for level := int64(0); level < n; level++ {
				total += t * (p["height"] + level*p["rise"]) * length
			}
		}
	}
	return total
}

// The triangular sum has degree at most four and the height sum at
// most two. Seven tiny catalogues determine the degree-six polynomial.
func byDifferences(p map[string]int64, n int64) *big.Int {
	var row [7]int64
	for k := range row {
		row[k] = panels(p, int64(k))
	}
	var total, term big.Int
	for k := range row {
		term.Binomial(n, int64(k))
		term.Mul(&term, big.NewInt(row[0]))
		total.Add(&total, &term)
		for i := 0; i < len(row)-k-1; i++ {
			row[i] = row[i+1] - row[i]
		}
	}
	return &total
}

func checkVolume(t *testing.T, p map[string]int64, want *big.Int) {
	t.Helper()
	before := maps.Clone(p)
	got := Solve(p)
	if !maps.Equal(p, before) {
		t.Fatalf("changed input %v to %v", before, p)
	}
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("input %v gave %v, want %v", p, got, want)
	}
	again := Solve(p)
	got.SetInt64(-1)
	if again == nil || again.Cmp(want) != 0 || !maps.Equal(p, before) {
		t.Fatalf("results or parameters shared mutable state for %v", before)
	}
}

func TestCatalogue(t *testing.T) {
	for _, cell := range []int64{24, 30, 36, 42, 48} {
		for _, thickness := range []int64{3, 4, 6} {
			for _, height := range []int64{20, 24, 30, 36} {
				for _, rise := range []int64{2, 4, 6} {
					p := map[string]int64{
						"cell": cell, "thickness": thickness,
						"height": height, "rise": rise,
					}
					for _, n := range []int64{0, 1, 2, 3, 4, 7, 11} {
						p["n"] = n
						checkVolume(t, p, big.NewInt(panels(p, n)))
					}
					// Include both sides of the native length cutoff and all
					// three possible remainders at the largest catalogue sizes.
					for _, n := range []int64{
						9999, 10000, 10001, 10002, 10003,
						// When cell=36 and thickness=3, 15*n+31 = 2^32.
						// The extra length carries across the low 64-bit word.
						286331151, 1000000007,
						999999999997, 999999999998, 999999999999, 1000000000000,
					} {
						p["n"] = n
						checkVolume(t, p, byDifferences(p, n))
					}
				}
			}
		}
	}
}
