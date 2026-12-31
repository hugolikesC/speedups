package expert

import (
	"maps"
	"math/big"
	"testing"
)

func literalTrails(n, hooks, clips int64) int64 {
	var total int64
	for last := int64(0); last < n; last++ {
		for middle := int64(0); middle < last; middle++ {
			for first := int64(0); first < middle; first++ {
				total += (clips + hooks*(middle-first)) * (clips + hooks*(last-middle))
			}
		}
	}
	return total
}

// A clip or a hook in the first gap of a leg gives hooks+clips choices.
// Any later hook marks the intervening exhibit just before that gap.
// With one such mark choose which leg contains it. With two there is
// exactly one on each leg, so display order determines all five roles.
func markedTrails(n, hooks, clips int64) *big.Int {
	basic := clips + hooks
	counts := [3]int64{basic * basic, 2 * basic * hooks, hooks * hooks}
	total := new(big.Int)
	for marks, weight := range counts {
		ways := new(big.Int).Binomial(n, 3+int64(marks))
		total.Add(total, ways.Mul(ways, big.NewInt(weight)))
	}
	return total
}

func checkTrails(t *testing.T, n, hooks, clips int64, want *big.Int) {
	t.Helper()
	input := map[string]int64{"n": n, "hooks": hooks, "clips": clips}
	saved := maps.Clone(input)
	got := Solve(input)
	if !maps.Equal(input, saved) || got == nil || got.Cmp(want) != 0 {
		t.Fatalf("input %v after call %v, got %v, want %v", saved, input, got, want)
	}
	next := Solve(input)
	if next == nil || next == got || !maps.Equal(saved, input) {
		t.Fatalf("result ownership or input mutation for %v", saved)
	}
	got.SetInt64(-1)
	if next.Cmp(want) != 0 {
		t.Fatalf("outputs share storage for %v", saved)
	}
}

func TestTrailExamples(t *testing.T) {
	// Three exhibits give one route with three choices per sign.
	// Four give two routes with 3*3 choices and two with 3*5 choices.
	for n, value := range []int64{0, 0, 0, 9, 48, 154} {
		checkTrails(t, int64(n), 2, 1, big.NewInt(value))
	}
}

func TestTrailLayouts(t *testing.T) {
	for hooks := int64(1); hooks <= 4; hooks++ {
		for clips := int64(0); clips <= 2; clips++ {
			for n := int64(0); n <= 18; n++ {
				want := big.NewInt(literalTrails(n, hooks, clips))
				checkTrails(t, n, hooks, clips, want)
				if n >= 5 && markedTrails(n, hooks, clips).Cmp(want) != 0 {
					t.Fatalf("marked count disagrees at %d, %d, %d", n, hooks, clips)
				}
			}
			for _, n := range []int64{
				3499, 3500, 3501, 3502, 100_000_000, 1<<32 - 1, 1 << 32, 1<<32 + 1,
				999_999_999_917, 999_999_999_999, 1_000_000_000_000,
			} {
				checkTrails(t, n, hooks, clips, markedTrails(n, hooks, clips))
			}
		}
	}
}
