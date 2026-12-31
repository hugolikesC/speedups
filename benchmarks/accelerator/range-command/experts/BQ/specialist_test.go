package expert

import (
	"maps"
	"math/big"
	"testing"
)

// The largest literal test has 2144 pairs at most 52736 mm each.
func railLiteral(n, scale, lag int64) int64 {
	var total int64
	for level := int64(0); level < n; level++ {
		for delay := int64(0); delay < level+2; delay++ {
			speed := 2 * scale * (level + 1)
			coasting := speed * (lag + delay)
			braking := (speed / 2) * (level + 1)
			total += coasting + braking
		}
	}
	return total
}

// A notch contributes a cubic after summing the linear delay term.
// Recover the quartic prefix independently from five literal totals
// using forward differences and the Newton binomial basis.
func railNewton(n, scale, lag int64) *big.Int {
	var samples [5]int64
	for i := range samples {
		samples[i] = railLiteral(int64(i), scale, lag)
	}
	total := new(big.Int)
	for k := range samples {
		weight := new(big.Int).Binomial(n, int64(k))
		total.Add(total, weight.Mul(weight, big.NewInt(samples[0])))
		for i := 0; i+1 < len(samples)-k; i++ {
			samples[i] = samples[i+1] - samples[i]
		}
	}
	return total
}

func checkRail(t *testing.T, n, scale, lag int64, want *big.Int) {
	t.Helper()
	params := map[string]int64{"n": n, "scale": scale, "lag": lag}
	before := maps.Clone(params)
	got := Solve(params)
	if !maps.Equal(params, before) {
		t.Fatalf("input changed from %v to %v", before, params)
	}
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("for %v got %v, want %v", params, got, want)
	}
}

func TestRailLiteral(t *testing.T) {
	for scale := int64(1); scale <= 4; scale++ {
		for lag := int64(0); lag <= 7; lag++ {
			for n := int64(0); n <= 24; n++ {
				checkRail(t, n, scale, lag, big.NewInt(railLiteral(n, scale, lag)))
			}
			checkRail(t, 64, scale, lag, big.NewInt(railLiteral(64, scale, lag)))
		}
	}
}

func TestRailLong(t *testing.T) {
	const maxN int64 = 1_000_000_000_000
	// At n = 2^32 - 1, scale = lag = 2, the middle word carries into
	// the top word. The last six counts exercise every division case.
	for _, n := range [...]int64{
		(1 << 16) - 1, 1 << 16, (1 << 16) + 1,
		(1 << 32) - 1, 1 << 32, (1 << 32) + 1,
		maxN - 5, maxN - 4, maxN - 3, maxN - 2, maxN - 1, maxN,
	} {
		for scale := int64(1); scale <= 4; scale++ {
			for lag := int64(0); lag <= 7; lag++ {
				checkRail(t, n, scale, lag, railNewton(n, scale, lag))
			}
		}
	}
}

func TestRailFreshResults(t *testing.T) {
	for _, n := range [...]int64{0, 1, 1_000_000_000_000} {
		params := map[string]int64{"n": n, "scale": 4, "lag": 7}
		first, second := Solve(params), Solve(params)
		if first == nil || second == nil || first == second {
			t.Fatal("each call must return a fresh integer")
		}
		first.SetInt64(-1)
		if second.Cmp(railNewton(n, 4, 7)) != 0 {
			t.Fatal("mutating a prior answer corrupted the next one")
		}
	}
}
