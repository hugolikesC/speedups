package expert

import (
	"maps"
	"math/big"
	"testing"
)

func printingParams(n, setup, opening, growth, cover, rate, sheets int64) map[string]int64 {
	return map[string]int64{
		"n": n, "setup": setup, "opening": opening, "growth": growth,
		"cover": cover, "sheet_cost": rate, "sheets": sheets,
	}
}

func checkPrinting(t *testing.T, p map[string]int64, want *big.Int) {
	t.Helper()
	before := maps.Clone(p)
	got := Solve(p)
	another := Solve(p)
	if got == nil || another == nil || got == another || got.Cmp(want) != 0 {
		t.Fatalf("params %v got %v want %v", p, got, want)
	}
	got.SetInt64(-1)
	if another.Cmp(want) != 0 || !maps.Equal(before, p) {
		t.Fatalf("unexpected input or result mutation for %v", before)
	}
}

func TestPrintedExamples(t *testing.T) {
	// The first three issues cost 1700, 4000 and 6975 cents.
	for n, cents := range []int64{0, 1700, 5700, 12675} {
		checkPrinting(t, printingParams(int64(n), 300, 40, 5, 20, 5, 3), big.NewInt(cents))
	}
}

func TestPrintingPairs(t *testing.T) {
	for n := int64(0); n <= 40; n++ {
		for g := int64(0); g <= 12; g++ {
			p := printingParams(n, 825, 117, g, 16, 9, 7)
			var total int64
			for issue := int64(0); issue < n; issue++ {
				for branch := int64(0); branch <= issue; branch++ {
					copies := p["opening"] + g*(issue-branch)
					price := p["cover"] + p["sheet_cost"]*(p["sheets"]+issue)
					total += p["setup"] + copies*price
				}
			}
			checkPrinting(t, p, big.NewInt(total))
		}
	}
}

// A branch has one original order plus a growth increment for each prior
// season. In issue i their sum uses C(i+1,1) and C(i+1,2). Multiplying by
// the linear page cost and summing over issues raises each binomial order.
func binomialCost(p map[string]int64) *big.Int {
	n, o, g := p["n"], p["opening"], p["growth"]
	r := p["sheet_cost"]
	base := p["cover"] + p["sheets"]*r
	weights := []int64{p["setup"] + o*base, 2*o*r + g*(base+r), 3 * g * r}
	total := new(big.Int)
	for j, weight := range weights {
		term := new(big.Int).Binomial(n+1, int64(j+2))
		total.Add(total, term.Mul(term, big.NewInt(weight)))
	}
	return total
}

func TestPrintingWide(t *testing.T) {
	for _, n := range []int64{
		9999, 10000, 10001, 10002, 1<<32 - 1, 1 << 32, 1<<32 + 1,
		999_999_999_977, 999_999_999_999, 1_000_000_000_000,
	} {
		for _, p := range []map[string]int64{
			printingParams(n, 250, 25, 0, 12, 3, 2),
			printingParams(n, 917, 61, 7, 31, 7, 4),
			printingParams(n, 1200, 150, 12, 40, 11, 7),
		} {
			checkPrinting(t, p, binomialCost(p))
		}
	}
}
