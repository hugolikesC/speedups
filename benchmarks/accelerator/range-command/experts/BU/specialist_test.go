package expert

import (
	"maps"
	"math/big"
	"testing"
)

func pricesBU(n, adult, junior, discount int64) map[string]int64 {
	return map[string]int64{
		"n": n, "adult": adult, "junior": junior,
		"bundle": adult + junior - discount,
	}
}

// Choose the two group sizes and count valid starting seats in each row.
// This control only visits sections with at most ten rows.
func byGroupSizeBU(n int64, p map[string]int64) int64 {
	var cents int64
	for width := int64(2); width <= n+1; width++ {
		for adults := int64(1); adults < width; adults++ {
			for juniors := int64(1); adults+juniors <= width; juniors++ {
				starts := width - adults - juniors + 1
				price := p["bundle"] + (adults-1)*p["adult"] + (juniors-1)*p["junior"]
				cents += starts * price
			}
		}
	}
	return cents
}

// Four nested sums with affine bounds turn the linear quote into a
// polynomial of degree at most five. Interpolate from six tiny sections.
func extrapolateBU(p map[string]int64) *big.Int {
	var deltas [6]int64
	for k := range deltas {
		deltas[k] = byGroupSizeBU(int64(k), p)
	}
	sum := new(big.Int)
	for order := range deltas {
		weight := new(big.Int).Binomial(p["n"], int64(order))
		sum.Add(sum, weight.Mul(weight, big.NewInt(deltas[0])))
		for j := 0; j+1 < len(deltas)-order; j++ {
			deltas[j] = deltas[j+1] - deltas[j]
		}
	}
	return sum
}

func checkBU(t *testing.T, p map[string]int64, want *big.Int) {
	t.Helper()
	before := maps.Clone(p)
	got := Solve(p)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("parameters %v gave %v, want %v", before, got, want)
	}
	if !maps.Equal(before, p) {
		t.Fatalf("parameters changed from %v to %v", before, p)
	}
}

func TestBUHandQuotes(t *testing.T) {
	// The second row adds two pair quotes and one quote of each
	// three-person composition to the first row's single pair.
	for n, cents := range []int64{0, 2350, 14200, 49950, 133700, 301700} {
		p := pricesBU(int64(n), 1800, 650, 100)
		checkBU(t, p, big.NewInt(cents))
	}
}

func TestBUGroupSizes(t *testing.T) {
	for _, adult := range []int64{1800, 1900, 2700, 3800} {
		for _, junior := range []int64{650, 900, 1250} {
			for _, discount := range []int64{100, 250, 400} {
				for n := int64(0); n <= 10; n++ {
					p := pricesBU(n, adult, junior, discount)
					checkBU(t, p, big.NewInt(byGroupSizeBU(n, p)))
				}
			}
		}
	}
}

func TestBUWideSections(t *testing.T) {
	rates := [][3]int64{{1800, 650, 400}, {3800, 1250, 100}, {2900, 950, 250}}
	for _, r := range rates {
		for _, n := range []int64{2047, 2048, 2049, 4096, 1 << 16, 1 << 32, 1 << 39} {
			p := pricesBU(n, r[0], r[1], r[2])
			checkBU(t, p, extrapolateBU(p))
		}
		// Twelve consecutive sizes cover every placement of factors 3 and 4.
		const limit int64 = 1_000_000_000_000
		for n := limit - 11; n <= limit; n++ {
			p := pricesBU(n, r[0], r[1], r[2])
			checkBU(t, p, extrapolateBU(p))
		}
	}
}

func TestBUFreshResults(t *testing.T) {
	for _, n := range []int64{0, 1, 1_000_000_000_000} {
		p := pricesBU(n, 3500, 1100, 150)
		a, b := Solve(p), Solve(p)
		if a == b {
			t.Fatal("shared result pointer")
		}
		snapshot := new(big.Int).Set(b)
		a.SetInt64(-1)
		if b.Cmp(snapshot) != 0 {
			t.Fatal("shared result storage")
		}
	}
}
