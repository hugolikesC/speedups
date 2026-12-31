package expert

import (
	"math/big"
	"testing"
)

// Count the underlying raw visits. An outer tap ends its own inner window.
func rawReadings(n, initial, growth int64) int64 {
	var total int64
	for end := int64(0); end < n; end++ {
		for inner := int64(1); inner <= end+1; inner++ {
			for outer := int64(1); inner+outer <= end+2; outer++ {
				for tap := int64(0); tap < outer; tap++ {
					for tick := end - tap - inner + 1; tick <= end-tap; tick++ {
						total += 2 * (initial + growth*tick)
					}
				}
			}
		}
	}
	return total
}

// Five nested sums of an affine cost give a polynomial of degree at most six.
// Newton interpolation only needs seven short replays for any requested n.
func interpolated(n, initial, growth int64) *big.Int {
	var row [7]int64
	for j := range row {
		row[j] = rawReadings(int64(j), initial, growth)
	}
	var total, term, coefficient big.Int
	for k := range row {
		term.Binomial(n, int64(k))
		coefficient.SetInt64(row[0])
		term.Mul(&term, &coefficient)
		total.Add(&total, &term)
		for j := 0; j+1 < len(row)-k; j++ {
			row[j] = row[j+1] - row[j]
		}
	}
	return &total
}

func checkReadingTotal(t *testing.T, n, initial, growth int64, want *big.Int) {
	t.Helper()
	params := map[string]int64{"n": n, "initial": initial, "growth": growth}
	run := func() *big.Int {
		t.Helper()
		got := Solve(params)
		if got == nil || got.Cmp(want) != 0 {
			t.Fatalf("n=%d initial=%d growth=%d got %v want %v", n, initial, growth, got, want)
		}
		g, exists := params["growth"]
		if len(params) != 3 || params["n"] != n || params["initial"] != initial || !exists || g != growth {
			t.Fatalf("changed input map %v", params)
		}
		if _, exists := params["n"]; !exists {
			t.Fatal("missing n after Solve")
		}
		return got
	}
	first, second := run(), run()
	first.SetInt64(-1)
	if first == second || second.Cmp(want) != 0 {
		t.Fatalf("answers share storage at n=%d", n)
	}
}

func TestShortReplays(t *testing.T) {
	for n, want := range []int64{0, 6, 48, 210, 672} {
		checkReadingTotal(t, int64(n), 3, 2, big.NewInt(want))
	}
	for n := int64(0); n <= 12; n++ {
		for _, initial := range []int64{1, 19, 48} {
			for growth := int64(0); growth <= 4; growth++ {
				want := rawReadings(n, initial, growth)
				checkReadingTotal(t, n, initial, growth, big.NewInt(want))
			}
		}
	}
}

func TestLargeReplays(t *testing.T) {
	for _, n := range []int64{2799, 2800, 2801, 65536, 1 << 32, 100000000003} {
		checkReadingTotal(t, n, 48, 4, interpolated(n, 48, 4))
	}
	// Sixty consecutive inputs cover every cancellation pattern modulo 4, 3 and 5.
	for d := int64(0); d < 60; d++ {
		n := int64(1_000_000_000_000) - d
		checkReadingTotal(t, n, 48, 4, interpolated(n, 48, 4))
		checkReadingTotal(t, n, 1, 0, interpolated(n, 1, 0))
	}
}
