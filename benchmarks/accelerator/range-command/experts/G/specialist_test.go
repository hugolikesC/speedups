package expert

import (
	"maps"
	"math/big"
	"testing"
)

func literalCuts(n, stretch, extra int64) int64 {
	var total int64
	for finish := int64(0); finish < n; finish++ {
		for cut := int64(0); cut < finish; cut++ {
			for start := int64(0); start < cut; start++ {
				err := stretch*(finish-cut) - (cut - start) - extra
				total += err * err
			}
		}
	}
	return total
}

// Each summation raises the degree by at most one. The quadratic summand
// gives a polynomial of degree at most five after three summations.
func cutsByDifferences(n, stretch, extra int64) *big.Int {
	var row [6]int64
	for i := range row {
		row[i] = literalCuts(int64(i), stretch, extra)
	}
	total := new(big.Int)
	var term big.Int
	for k := range row {
		term.Binomial(n, int64(k))
		term.Mul(&term, big.NewInt(row[0]))
		total.Add(total, &term)
		for j := 0; j+1 < len(row)-k; j++ {
			row[j] = row[j+1] - row[j]
		}
	}
	return total
}

func checkCutTotal(t *testing.T, n, stretch, extra int64, want *big.Int) {
	t.Helper()
	params := map[string]int64{"n": n, "stretch": stretch, "extra": extra}
	before := maps.Clone(params)
	got := Solve(params)
	if !maps.Equal(params, before) {
		t.Fatalf("changed input %v to %v", before, params)
	}
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("for %v got %v, want %v", params, got, want)
	}
}

func TestSmallCuts(t *testing.T) {
	for n := int64(0); n <= 15; n++ {
		for r := int64(1); r <= 3; r++ {
			for e := int64(-12); e <= 24; e++ {
				checkCutTotal(t, n, r, e, big.NewInt(literalCuts(n, r, e)))
			}
		}
	}
}

func TestCutTotalsAtLimits(t *testing.T) {
	for _, n := range []int64{
		4_999, 5_000, 5_001, 1_999_999, 2_000_000, 2_000_001,
		999_999_999_949, 999_999_999_999, 1_000_000_000_000,
	} {
		for r := int64(1); r <= 3; r++ {
			for _, e := range []int64{-12, -1, 0, 1, 2, 24} {
				checkCutTotal(t, n, r, e, cutsByDifferences(n, r, e))
			}
		}
	}
}

func TestCutResultsAreIndependent(t *testing.T) {
	for _, n := range []int64{0, 5, 50_000, 1_000_000_000_000} {
		params := map[string]int64{"n": n, "stretch": 3, "extra": -12}
		first, second := Solve(params), Solve(params)
		want := new(big.Int).Set(second)
		first.Add(first, big.NewInt(1))
		if second.Cmp(want) != 0 {
			t.Fatalf("result shared storage at n=%d", n)
		}
	}
}
