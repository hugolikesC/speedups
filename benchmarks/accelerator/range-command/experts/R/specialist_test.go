package expert

import (
	"maps"
	"math/big"
	"testing"
)

// Only used on displays with at most 14 trays.
func smallTravel(n, reach, spacing, thickness int64) int64 {
	var distance int64
	for tray := int64(0); tray < n; tray++ {
		for stack := int64(0); stack <= tray; stack++ {
			for target := int64(0); target <= stack; target++ {
				for depth := int64(0); depth <= target; depth++ {
					distance += 2 * (reach + spacing*stack + thickness*depth)
				}
			}
		}
	}
	return distance
}

// Four cumulative sums of a linear cost have degree at most five.
// Interpolate from six tiny literal displays in the Newton basis.
func interpolatedTravel(n, reach, spacing, thickness int64) *big.Int {
	var samples [6]int64
	for i := range samples {
		samples[i] = smallTravel(int64(i), reach, spacing, thickness)
	}
	total := new(big.Int)
	for order := range samples {
		basis := new(big.Int).Binomial(n, int64(order))
		term := new(big.Int).Mul(basis, big.NewInt(samples[0]))
		total.Add(total, term)
		for i := 0; i+1 < len(samples)-order; i++ {
			samples[i] = samples[i+1] - samples[i]
		}
	}
	return total
}

func checkTravel(t *testing.T, n, reach, spacing, thickness int64, want *big.Int) {
	t.Helper()
	params := map[string]int64{
		"n": n, "reach": reach, "spacing": spacing, "thickness": thickness,
	}
	before := maps.Clone(params)
	got := Solve(params)
	if !maps.Equal(params, before) {
		t.Fatal("input map changed")
	}
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("params %v got %v want %v", params, got, want)
	}
	got.SetInt64(-1)
	again := Solve(params)
	if again == nil || again.Cmp(want) != 0 || got.Sign() != -1 || !maps.Equal(params, before) {
		t.Fatalf("result sharing or input mutation for %v", before)
	}
}

func TestShortDisplays(t *testing.T) {
	// Two trays give five moves each way, three on stack one and one at depth one.
	for n, want := range []int64{0, 240, 1718, 6708} {
		checkTravel(t, int64(n), 120, 85, 4, big.NewInt(want))
	}
	for n := int64(0); n <= 14; n++ {
		for _, profile := range [][3]int64{{120, 85, 4}, {183, 119, 12}, {260, 150, 18}} {
			r, s, h := profile[0], profile[1], profile[2]
			checkTravel(t, n, r, s, h, big.NewInt(smallTravel(n, r, s, h)))
		}
	}
}

func TestTravelAcrossIntegerWidths(t *testing.T) {
	for _, n := range []int64{
		4095, 4096, 4097, 8192, 2_999_999_999, 3_000_000_000, 3_000_000_001,
		999_999_999_971, 999_999_999_999, 1_000_000_000_000,
	} {
		for _, profile := range [][3]int64{{260, 150, 18}, {181, 97, 4}, {120, 85, 13}} {
			r, s, h := profile[0], profile[1], profile[2]
			checkTravel(t, n, r, s, h, interpolatedTravel(n, r, s, h))
		}
	}
}
