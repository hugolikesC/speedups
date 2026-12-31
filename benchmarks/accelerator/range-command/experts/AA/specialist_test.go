package expert

import (
	"maps"
	"math/big"
	"testing"
)

func checkTickets(t *testing.T, n, stride int64, want *big.Int) {
	t.Helper()
	params := map[string]int64{"n": n, "stride": stride}
	before := maps.Clone(params)
	got := Solve(params)
	if !maps.Equal(params, before) {
		t.Fatalf("Solve changed parameters for n=%d stride=%d", n, stride)
	}
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("n=%d stride=%d got %v, want %v", n, stride, got, want)
	}
	other := Solve(params)
	if other == nil || other == got || !maps.Equal(params, before) {
		t.Fatalf("repeated call failed for n=%d stride=%d", n, stride)
	}
	got.Add(got, big.NewInt(1))
	if other.Cmp(want) != 0 {
		t.Fatalf("result storage is shared or changed for n=%d stride=%d", n, stride)
	}
}

func TestTicketTriples(t *testing.T) {
	for n := int64(0); n <= 18; n++ {
		for stride := int64(1); stride <= 12; stride++ {
			var total int64
			for first := int64(0); first < n; first++ {
				for middle := first + 1; middle < n; middle++ {
					left := stride * (middle - first)
					for last := middle + 1; last < n; last++ {
						right := stride * (last - middle)
						total += (right - left) * (right - left)
					}
				}
			}
			checkTickets(t, n, stride, big.NewInt(total))
			if byGap(n, stride).Cmp(big.NewInt(total)) != 0 {
				t.Fatalf("gap control disagrees for n=%d stride=%d", n, stride)
			}
		}
	}
}

// For outer distance h the middle offsets 1..h-1 contribute
// sum (h-2j)^2 = h(h-1)(h-2)/3. There are n-h outer pairs.
// Compute this weighted sum from the first four moments on 0..n-1.
func byGap(n, stride int64) *big.Int {
	s1 := new(big.Int).Mul(big.NewInt(n), big.NewInt(n-1))
	s1.Quo(s1, big.NewInt(2))
	s2 := new(big.Int).Mul(s1, big.NewInt(2*n-1))
	s2.Quo(s2, big.NewInt(3))
	s3 := new(big.Int).Mul(s1, s1)
	bracket := new(big.Int).Mul(s1, big.NewInt(6))
	bracket.Sub(bracket, big.NewInt(1))
	s4 := new(big.Int).Mul(s2, bracket)
	s4.Quo(s4, big.NewInt(5))

	total := new(big.Int).Mul(s3, big.NewInt(n+3))
	total.Add(total, new(big.Int).Mul(s1, big.NewInt(2*n)))
	total.Sub(total, new(big.Int).Mul(s2, big.NewInt(3*n+2)))
	total.Sub(total, s4)
	total.Quo(total, big.NewInt(3))
	return total.Mul(total, big.NewInt(stride*stride))
}

func TestTicketBoundaries(t *testing.T) {
	sizes := []int64{2048, 2049, 2050, 1_000_001, 3_037_000_501,
		999_999_999_997, 999_999_999_999, 1_000_000_000_000}
	for _, n := range sizes {
		for stride := int64(1); stride <= 12; stride++ {
			checkTickets(t, n, stride, byGap(n, stride))
		}
	}
}
