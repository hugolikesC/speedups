package expert

import (
	"maps"
	"math/big"
	"testing"
)

type club struct {
	walkers, joiners, first, extra int64
}

func (c club) params(n int64) map[string]int64 {
	return map[string]int64{
		"n":       n,
		"walkers": c.walkers,
		"joiners": c.joiners,
		"first_m": c.first,
		"extra_m": c.extra,
	}
}

// Only called for outing numbers below 32. Even the largest party then
// has at most 106 people and the longest segment is at most 1345 metres.
func (c club) oneWalk(outing int64) int64 {
	party := c.walkers + outing*c.joiners
	var total int64
	for leg := int64(0); leg <= outing; leg++ {
		metres := c.first + c.extra*leg
		total += 2 * metres * party
	}
	return total
}

func checkWalk(t *testing.T, c club, n int64, want *big.Int) {
	t.Helper()
	params := c.params(n)
	original := maps.Clone(params)
	got := Solve(params)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("club %v with %d outings got %v, want %v", c, n, got, want)
	}
	if !maps.Equal(original, params) {
		t.Fatalf("input changed from %v to %v", original, params)
	}
}

func TestLiteralWalks(t *testing.T) {
	for w := int64(6); w <= 13; w++ {
		for j := int64(0); j <= 3; j++ {
			for e := int64(5); e <= 20; e += 5 {
				for _, f := range []int64{350, 525, 725} {
					c := club{w, j, f, e}
					expected := new(big.Int)
					checkWalk(t, c, 0, expected)
					for i := int64(0); i < 32; i++ {
						expected.Add(expected, big.NewInt(c.oneWalk(i)))
						checkWalk(t, c, i+1, expected)
					}
				}
			}
		}
	}
}

// Each outing contributes a cubic, so its values on 0..3 determine the
// Newton coefficients. The sum of binomial(i,k) over i<n is binomial(n,k+1).
func (c club) byDifferences(n int64) *big.Int {
	values := [4]int64{c.oneWalk(0), c.oneWalk(1), c.oneWalk(2), c.oneWalk(3)}
	total := new(big.Int)
	for order := 0; order < len(values); order++ {
		weight := new(big.Int).Binomial(n, int64(order+1))
		total.Add(total, weight.Mul(weight, big.NewInt(values[0])))
		for i := 0; i < len(values)-order-1; i++ {
			values[i] = values[i+1] - values[i]
		}
	}
	return total
}

func TestLargeWalks(t *testing.T) {
	const maximum int64 = 1000000000000
	clubs := []club{
		{6, 0, 350, 5}, {13, 3, 725, 20},
		{8, 1, 500, 15}, {11, 2, 675, 10},
	}
	for _, c := range clubs {
		for _, n := range []int64{9999, 10000, 10001, 10002, 1000000, 4294967295, 4294967296, 4294967297} {
			checkWalk(t, c, n, c.byDifferences(n))
		}
		// Cover every pair of divisibility choices for four and three.
		for offset := int64(0); offset < 12; offset++ {
			n := maximum - offset
			checkWalk(t, c, n, c.byDifferences(n))
		}
	}
}

func TestFreshWalkTotal(t *testing.T) {
	c := club{12, 3, 675, 20}
	for _, n := range []int64{0, 1, 90, 1000000000000} {
		params := c.params(n)
		first := Solve(params)
		second := Solve(params)
		first.SetInt64(-1)
		if first == second || second.Cmp(c.byDifferences(n)) != 0 {
			t.Fatalf("answers shared storage for %d outings", n)
		}
	}
}
