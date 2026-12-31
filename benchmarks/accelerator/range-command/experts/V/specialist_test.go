package expert

import (
	"maps"
	"math/big"
	"testing"
)

func checkRibbon(t *testing.T, params map[string]int64, want *big.Int) {
	t.Helper()
	before := maps.Clone(params)
	got := Solve(params)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("parameters %v gave %v, want %v", before, got, want)
	}
	if !maps.Equal(params, before) {
		t.Fatalf("parameters changed from %v to %v", before, params)
	}
}

func TestHandCuts(t *testing.T) {
	// Four successive cuts measure 133, 148, 163 and 178 millimetres.
	p := map[string]int64{"base_mm": 130, "trim_mm": 3, "step_mm": 15}
	for n, mm := range []int64{0, 0, 281, 888, 1866} {
		p["n"] = int64(n)
		checkRibbon(t, p, big.NewInt(mm))
	}
}

func TestSmallCatalogues(t *testing.T) {
	for base := int64(80); base <= 190; base += 10 {
		for trim := int64(0); trim <= 4; trim++ {
			for step := int64(5); step <= 20; step += 5 {
				p := map[string]int64{"base_mm": base, "trim_mm": trim, "step_mm": step}
				for n := int64(0); n <= 8; n++ {
					p["n"] = n
					var mm int64
					for backing := int64(0); backing < n; backing++ {
						for overlay := int64(0); overlay < backing; overlay++ {
							mm += base + backing*step + trim
							mm += base + overlay*step + trim
						}
					}
					checkRibbon(t, p, big.NewInt(mm))
				}
			}
		}
	}
}

// For backing b the sum of overlay indices is C(b,2), while the
// backing index contributes b*b = b + 2*C(b,2). Summing these counts
// uses C(n,2) and C(n,3) independently of the two-word implementation.
func totalByBacking(n, base, trim, step int64) *big.Int {
	pairs := new(big.Int).Binomial(n, 2)
	triples := new(big.Int).Binomial(n, 3)
	pairs.Mul(pairs, big.NewInt(2*(base+trim)+step))
	triples.Mul(triples, big.NewInt(3*step))
	return pairs.Add(pairs, triples)
}

func TestWideCatalogues(t *testing.T) {
	for _, n := range []int64{
		1_000_000, 2_000_000, 1 << 32, (1 << 33) + 1,
		999_999_999_997, 999_999_999_998, 999_999_999_999, 1_000_000_000_000,
	} {
		for _, profile := range [][3]int64{{80, 0, 5}, {120, 3, 10}, {180, 2, 15}, {190, 4, 20}} {
			base, trim, step := profile[0], profile[1], profile[2]
			p := map[string]int64{"n": n, "base_mm": base, "trim_mm": trim, "step_mm": step}
			checkRibbon(t, p, totalByBacking(n, base, trim, step))
		}
	}
}

func TestIndependentResults(t *testing.T) {
	for _, n := range []int64{0, 3, 1_000_000_000_000} {
		p := map[string]int64{"n": n, "base_mm": 100, "trim_mm": 2, "step_mm": 5}
		first, second := Solve(p), Solve(p)
		if first == second {
			t.Fatal("shared result pointer")
		}
		first.SetInt64(-1)
		if second.Cmp(totalByBacking(n, 100, 2, 5)) != 0 {
			t.Fatal("changing one answer affected another")
		}
	}
}
