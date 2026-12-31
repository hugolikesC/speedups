package expert

import (
	"maps"
	"math/big"
	"testing"
)

func settingsAN(n int64, profile [4]int64) map[string]int64 {
	return map[string]int64{
		"n": n, "stroke": profile[0], "lift": profile[1],
		"growth": profile[2], "curve": profile[3],
	}
}

// Evaluate a small plate by visiting every mark, including the central one.
func literalAN(n int64, p map[string]int64) int64 {
	var travel int64
	for row := int64(0); row < n; row++ {
		for column := int64(0); column < n; column++ {
			for mark := int64(0); mark < 2*row+1; mark++ {
				offset := mark - row
				length := p["stroke"] + p["growth"]*column + p["curve"]*offset*offset
				travel += 2*length + 2*p["lift"]
			}
		}
	}
	return travel
}

// The summand is quadratic and each of three sums with affine bounds
// raises degree by at most one. Newton interpolation thus needs six totals.
func extrapolateAN(p map[string]int64) *big.Int {
	var differences [6]int64
	for i := range differences {
		differences[i] = literalAN(int64(i), p)
	}
	total := new(big.Int)
	for k := range differences {
		weight := new(big.Int).Binomial(p["n"], int64(k))
		total.Add(total, weight.Mul(weight, big.NewInt(differences[0])))
		for i := 0; i+1 < len(differences)-k; i++ {
			differences[i] = differences[i+1] - differences[i]
		}
	}
	return total
}

func checkPlateAN(t *testing.T, p map[string]int64, want *big.Int) {
	t.Helper()
	before := maps.Clone(p)
	got := Solve(p)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("settings %v gave %v, want %v", before, got, want)
	}
	if !maps.Equal(before, p) {
		t.Fatalf("changed settings from %v to %v", before, p)
	}
}

func TestANHandTotals(t *testing.T) {
	// The two-by-two plate has row distances of 2220 and 6668.
	for n, micrometres := range []int64{0, 1100, 8888, 30312, 72640} {
		p := settingsAN(int64(n), [4]int64{500, 50, 10, 1})
		checkPlateAN(t, p, big.NewInt(micrometres))
	}
}

func TestANLiteral(t *testing.T) {
	for _, stroke := range []int64{500, 725, 900} {
		for _, lift := range []int64{50, 65, 90} {
			for _, growth := range []int64{10, 35, 60} {
				for _, curve := range []int64{1, 4, 7} {
					for n := int64(0); n <= 10; n++ {
						p := settingsAN(n, [4]int64{stroke, lift, growth, curve})
						checkPlateAN(t, p, big.NewInt(literalAN(n, p)))
					}
				}
			}
		}
	}
}

func TestANWide(t *testing.T) {
	profiles := [][4]int64{
		{500, 50, 10, 1}, {900, 90, 60, 7},
		{625, 80, 15, 6}, {875, 55, 55, 2},
	}
	for _, n := range []int64{
		4095, 4096, 4097, 4098, 4099, 8192, 1 << 26,
		1 << 32, 1 << 39, (1 << 39) + 1,
		999_999_999_997, 999_999_999_998, 999_999_999_999, 1_000_000_000_000,
	} {
		for _, profile := range profiles {
			p := settingsAN(n, profile)
			checkPlateAN(t, p, extrapolateAN(p))
		}
	}
}

func TestANFreshResults(t *testing.T) {
	for _, n := range []int64{0, 1, 1_000_000_000_000} {
		p := settingsAN(n, [4]int64{900, 90, 60, 7})
		a, b := Solve(p), Solve(p)
		if a == b {
			t.Fatal("result pointer reused")
		}
		want := new(big.Int).Set(b)
		a.SetInt64(-1)
		if b.Cmp(want) != 0 {
			t.Fatal("result storage shared")
		}
	}
}
