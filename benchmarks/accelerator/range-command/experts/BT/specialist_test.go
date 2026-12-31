package expert

import (
	"maps"
	"math/big"
	"testing"
)

func stencil(n, width, height, pitch, film, rise int64) map[string]int64 {
	return map[string]int64{
		"n": n, "width": width, "height": height,
		"pitch": pitch, "film": film, "rise": rise,
	}
}

// Enumerate three independent step counts directly. For n <= 16 each
// individual volume is at most 1000 * 1150 * 90 cubic micrometres.
func literal(p map[string]int64, n int64) *big.Int {
	if n > 16 {
		panic("literal check requires a small budget")
	}
	sum := new(big.Int)
	for a := int64(0); a < n; a++ {
		w := p["width"] + a*p["pitch"]
		for b := int64(0); a+b < n; b++ {
			h := p["height"] + b*p["pitch"]
			for c := int64(0); a+b+c < n; c++ {
				f := p["film"] + c*p["rise"]
				sum.Add(sum, big.NewInt(w*h*f))
			}
		}
	}
	return sum
}

// Three nested sums over linear limits increase the volume polynomial's
// degree from three to at most six. Recover it from seven tiny budgets
// using forward differences, independently of the volume factorization.
func interpolated(p map[string]int64) *big.Int {
	var row [7]*big.Int
	for j := range row {
		row[j] = literal(p, int64(j))
	}
	result := new(big.Int)
	for order := range row {
		weight := new(big.Int).Binomial(p["n"], int64(order))
		result.Add(result, weight.Mul(weight, row[0]))
		for j := 0; j < len(row)-1-order; j++ {
			row[j].Sub(row[j+1], row[j])
		}
	}
	return result
}

func compare(t *testing.T, p map[string]int64, want *big.Int) {
	t.Helper()
	before := maps.Clone(p)
	got := Solve(p)
	if !maps.Equal(p, before) {
		t.Fatalf("input changed from %v to %v", before, p)
	}
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("parameters %v got %v want %v", p, got, want)
	}
}

func TestSmallBudgets(t *testing.T) {
	// The first level has one print. The next adds volumes 88000,
	// 88000 and 90000. The third adds six more prints.
	for n, want := range []int64{0, 80000, 346000, 932800} {
		compare(t, stencil(int64(n), 100, 100, 10, 8, 1), big.NewInt(want))
	}
	for _, settings := range [][5]int64{
		{100, 100, 10, 8, 1}, {125, 300, 25, 12, 2}, {160, 250, 20, 10, 5},
		{200, 200, 50, 15, 1}, {250, 400, 50, 15, 5},
	} {
		for n := int64(0); n <= 16; n++ {
			p := stencil(n, settings[0], settings[1], settings[2], settings[3], settings[4])
			compare(t, p, literal(p, n))
		}
	}
}

func TestCutoffsAndLongBudgets(t *testing.T) {
	const limit int64 = 1_000_000_000_000
	for _, n := range []int64{511, 512, 513, 65535, 65536, 65537, limit - 37, limit - 1, limit} {
		for _, p := range []map[string]int64{
			stencil(n, 250, 400, 50, 15, 5),
			stencil(n, 100, 100, 10, 8, 1),
			stencil(n, 125, 250, 25, 12, 2),
		} {
			compare(t, p, interpolated(p))
		}
	}
}

func TestFreshResults(t *testing.T) {
	for _, n := range []int64{0, 1, 512, 1024, 1_000_000_000_000} {
		p := stencil(n, 160, 300, 20, 10, 2)
		a, b := Solve(p), Solve(p)
		if a == nil || b == nil || a == b {
			t.Fatal("expected two independent results")
		}
		saved := new(big.Int).Set(b)
		a.Add(a, big.NewInt(1))
		if b.Cmp(saved) != 0 {
			t.Fatal("a later result shares writable storage")
		}
	}
}
