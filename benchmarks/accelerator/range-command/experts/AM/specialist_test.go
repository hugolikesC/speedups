package expert

import (
	"maps"
	"math/big"
	"testing"
)

func corridor(n, trunk, extension, runs, extra int64) map[string]int64 {
	return map[string]int64{
		"n": n, "trunk": trunk, "extension": extension,
		"runs": runs, "extra": extra,
	}
}

func requireTotal(t *testing.T, params map[string]int64, want *big.Int) {
	t.Helper()
	before := maps.Clone(params)
	got := Solve(params)
	if !maps.Equal(before, params) {
		t.Fatalf("changed parameters from %v to %v", before, params)
	}
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("for %v got %v want %v", before, got, want)
	}
	other := Solve(params)
	got.SetInt64(-1)
	if other == nil || other.Cmp(want) != 0 || !maps.Equal(before, params) {
		t.Fatalf("result storage or inputs shared for %v", before)
	}
}

func TestFirstPairs(t *testing.T) {
	// The first three line contributions are 0, 800*4*5 and
	// 800*4*6 + 950*5*6. A fourth line adds 7*(3200+4750+6600).
	for n, total := range []int64{0, 0, 16000, 63700, 165550} {
		requireTotal(t, corridor(int64(n), 800, 150, 4, 1), big.NewInt(total))
	}
}

func TestSmallSchedules(t *testing.T) {
	for _, trunk := range []int64{800, 1600, 3500} {
		for _, extension := range []int64{150, 500, 750} {
			for _, runs := range []int64{4, 13, 18} {
				for extra := int64(0); extra <= 3; extra++ {
					for n := int64(0); n <= 16; n++ {
						var want int64
						for i := int64(0); i < n; i++ {
							for j := int64(0); j < i; j++ {
								want += (trunk + j*extension) * (runs + j*extra) * (runs + i*extra)
							}
						}
						requireTotal(t, corridor(n, trunk, extension, runs, extra), big.NewInt(want))
					}
				}
			}
		}
	}
}

// Measure each segment separately for a sample network of at most eleven
// lines. Squaring counted departures includes same-line pairs and counts
// the rest twice, so subtract the individual squares before halving.
func segmentSample(params map[string]int64, lines int64) int64 {
	var total int64
	for segment := int64(0); segment < lines; segment++ {
		metres := params["extension"]
		if segment == 0 {
			metres = params["trunk"]
		}
		var sum, squares int64
		for line := segment; line < lines; line++ {
			f := params["runs"] + line*params["extra"]
			sum += f
			squares += f * f
		}
		total += metres * ((sum*sum - squares) / 2)
	}
	return total
}

// A cubic summand and two nested sums give degree at most five in n.
// Interpolate six small, independently counted samples at odd sizes.
func interpolate(t *testing.T, params map[string]int64) *big.Int {
	t.Helper()
	var total big.Rat
	for i := int64(1); i <= 11; i += 2 {
		term := new(big.Rat).SetInt64(segmentSample(params, i))
		for j := int64(1); j <= 11; j += 2 {
			if i != j {
				term.Mul(term, big.NewRat(params["n"]-j, i-j))
			}
		}
		total.Add(&total, term)
	}
	if !total.IsInt() {
		t.Fatalf("nonintegral control for %v", params)
	}
	return new(big.Int).Set(total.Num())
}

func TestTransitionsAndTrillionLines(t *testing.T) {
	const top int64 = 1_000_000_000_000
	for _, n := range []int64{1023, 1024, 1025, 32767, 32768, 32769, top - 97, top - 1, top} {
		for _, params := range []map[string]int64{
			corridor(n, 3500, 750, 18, 0),
			corridor(n, 1200, 250, 7, 1),
			corridor(n, 2400, 400, 12, 2),
			corridor(n, 3500, 750, 18, 3),
		} {
			requireTotal(t, params, interpolate(t, params))
		}
	}
}
