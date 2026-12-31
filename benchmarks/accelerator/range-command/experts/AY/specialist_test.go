package expert

import (
	"maps"
	"math/big"
	"testing"
)

type layout struct {
	mass, pitch, front, tread int64
}

func layouts() []layout {
	return []layout{
		{20, 110, -250, 45},
		{180, 250, -250, 120},
		{179, 250, 50, 45},
		{41, 115, 0, 120},
		{105, 185, 30, 60},
		{97, 210, -150, 75},
	}
}

// Only small layouts are enumerated. Each slot is counted separately.
func literal(n int64, p layout) int64 {
	var sum int64
	for tier := int64(0); tier < n; tier++ {
		y := p.front + tier*p.tread
		for slot := int64(0); slot <= 2*tier; slot++ {
			x := (slot - tier) * p.pitch
			sum += p.mass * (x*x + y*y)
		}
	}
	return sum
}

// A tier contributes a cubic, so cumulative totals have degree at most four.
// Recover the five Newton coefficients from five literal totals.
func interpolate(n int64, p layout) *big.Int {
	var row [5]int64
	for j := range row {
		row[j] = literal(int64(j), p)
	}
	answer := new(big.Int)
	for j := 0; j < len(row); j++ {
		factor := new(big.Int).Binomial(n, int64(j))
		answer.Add(answer, factor.Mul(factor, big.NewInt(row[0])))
		for k := 0; k+1 < len(row)-j; k++ {
			row[k] = row[k+1] - row[k]
		}
	}
	return answer
}

func checkLayout(t *testing.T, n int64, p layout, want *big.Int) {
	t.Helper()
	args := map[string]int64{
		"n": n, "mass": p.mass, "pitch": p.pitch, "front": p.front, "tread": p.tread,
	}
	saved := maps.Clone(args)
	got := Solve(args)
	if !maps.Equal(args, saved) {
		t.Fatalf("input changed for %v", saved)
	}
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("for %v got %v, want %v", saved, got, want)
	}
	again := Solve(args)
	if again == nil || got == again || !maps.Equal(args, saved) {
		t.Fatalf("repeat call violated ownership for %v", saved)
	}
	got.Add(got, big.NewInt(1))
	if again.Cmp(want) != 0 {
		t.Fatalf("second result changed for %v", saved)
	}
}

func TestSmallTurntables(t *testing.T) {
	for _, p := range layouts() {
		for n := int64(0); n <= 24; n++ {
			want := big.NewInt(literal(n, p))
			checkLayout(t, n, p, want)
			if interpolate(n, p).Cmp(want) != 0 {
				t.Fatalf("interpolation mismatch for %v and n=%d", p, n)
			}
		}
	}
}

func TestLargeTurntables(t *testing.T) {
	const maxN = 1_000_000_000_000
	for _, p := range layouts() {
		for _, n := range []int64{
			1023, 1024, 1025, 32767, 32768, 32769,
			1_000_000_007, maxN - 2, maxN - 1, maxN,
		} {
			checkLayout(t, n, p, interpolate(n, p))
		}
	}
}
