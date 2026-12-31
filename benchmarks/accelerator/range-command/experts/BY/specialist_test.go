package expert

import (
	"maps"
	"math/big"
	"testing"
)

// Literal samples use at most 12 sessions. There are at most 650 settings
// and every product is bounded by (4+6*12)*(600+20*22) milliseconds.
func played(n int64, p map[string]int64) *big.Int {
	if n < 0 || n > 12 {
		panic("unexpected literal sample size")
	}
	var ms int64
	for session := int64(0); session < n; session++ {
		for level := int64(0); level <= session; level++ {
			beats := p["count_in"] + p["bar_beats"]*(level+1)
			for setting := int64(0); setting <= 2*level; setting++ {
				gap := p["target_ms"] + p["step_ms"]*(2*level-setting)
				ms += beats * gap
			}
		}
	}
	return big.NewInt(ms)
}

// The level total has degree three. The two prefix sums over levels
// and sessions give degree at most five. Interpolate six literal totals.
func fromDifferences(p map[string]int64) *big.Int {
	var v [6]*big.Int
	for i := range v {
		v[i] = played(int64(i), p)
	}
	answer := new(big.Int)
	for k := 0; k < len(v); k++ {
		weight := new(big.Int).Binomial(p["n"], int64(k))
		answer.Add(answer, weight.Mul(weight, v[0]))
		for i := 0; i+1 < len(v)-k; i++ {
			v[i].Sub(v[i+1], v[i])
		}
	}
	return answer
}

func verifyWarmup(t *testing.T, p map[string]int64, want *big.Int) {
	t.Helper()
	saved := maps.Clone(p)
	got := Solve(p)
	next := Solve(p)
	if got == nil || next == nil || got == next || got.Cmp(want) != 0 {
		t.Fatalf("profile %v got %v and %v, want fresh %v", saved, got, next, want)
	}
	got.SetInt64(-99)
	if next.Cmp(want) != 0 || !maps.Equal(p, saved) {
		t.Fatalf("changed input or other result for %v", saved)
	}
}

func TestHandTotals(t *testing.T) {
	p := map[string]int64{"count_in": 1, "bar_beats": 2, "target_ms": 400, "step_ms": 5}
	for n, want := range []int64{0, 1200, 8475, 30100} {
		p["n"] = int64(n)
		verifyWarmup(t, p, big.NewInt(want))
	}
}

func TestAllWarmupProfiles(t *testing.T) {
	for _, count := range []int64{1, 2, 4} {
		for _, beats := range []int64{2, 3, 4, 6} {
			for target := int64(400); target <= 600; target += 25 {
				for step := int64(5); step <= 20; step += 5 {
					p := map[string]int64{"count_in": count, "bar_beats": beats, "target_ms": target, "step_ms": step}
					for _, n := range []int64{0, 1, 2, 5, 12} {
						p["n"] = n
						verifyWarmup(t, p, played(n, p))
					}
				}
			}
		}
	}
}

func TestLongWarmups(t *testing.T) {
	const limit int64 = 1_000_000_000_000
	for _, fields := range [][4]int64{{1, 2, 400, 5}, {1, 6, 400, 20}, {2, 3, 475, 15}, {4, 6, 600, 20}} {
		p := map[string]int64{"count_in": fields[0], "bar_beats": fields[1], "target_ms": fields[2], "step_ms": fields[3]}
		for _, n := range []int64{2047, 2048, 2049, 5000, 10_000_000, 200_000_000, limit - 999, limit - 2, limit - 1, limit} {
			p["n"] = n
			verifyWarmup(t, p, fromDifferences(p))
		}
	}
}
