package expert

import (
	"maps"
	"math/big"
	"testing"
)

func trip(n, lead, pitch, empty, single, full, handoff int64) map[string]int64 {
	return map[string]int64{
		"n": n, "lead": lead, "pitch": pitch, "empty": empty,
		"single": single, "full": full, "handoff": handoff,
	}
}

// Direct enumeration is confined to fewer than fifty entrances.
func enumerate(p map[string]int64) *big.Int {
	var ms int64
	for far := int64(0); far < p["n"]; far++ {
		for near := int64(0); near < far; near++ {
			first := p["lead"] + p["pitch"]*near
			second := p["lead"] + p["pitch"]*far
			ms += p["empty"]*first + p["single"]*(second-first) + p["full"]*second + 2*p["handoff"]
		}
	}
	return big.NewInt(ms)
}

// For each far index j there are j visits ending there. Their far
// indices sum to j squared and their near indices sum to j*(j-1)/2.
// Compute totals for the three travel legs separately.
func byDistance(p map[string]int64) *big.Int {
	n := p["n"]
	pairs := new(big.Int).Mul(big.NewInt(n), big.NewInt(n-1))
	pairs.Quo(pairs, big.NewInt(2))
	far := new(big.Int).Mul(pairs, big.NewInt(2*n-1))
	far.Quo(far, big.NewInt(3))
	near := new(big.Int).Sub(far, pairs)
	near.Quo(near, big.NewInt(2))
	gap := new(big.Int).Sub(far, near)

	lead := new(big.Int).Mul(pairs, big.NewInt(p["lead"]))
	pitch := big.NewInt(p["pitch"])
	outward := new(big.Int).Mul(near, pitch)
	outward.Add(outward, lead)
	between := new(big.Int).Mul(gap, pitch)
	inward := new(big.Int).Mul(far, pitch)
	inward.Add(inward, lead)

	total := new(big.Int).Mul(pairs, big.NewInt(2*p["handoff"]))
	total.Add(total, outward.Mul(outward, big.NewInt(p["empty"])))
	total.Add(total, between.Mul(between, big.NewInt(p["single"])))
	total.Add(total, inward.Mul(inward, big.NewInt(p["full"])))
	return total
}

func requireTrip(t *testing.T, p map[string]int64, want *big.Int) {
	t.Helper()
	before := maps.Clone(p)
	got := Solve(p)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("params %v gave %v, want %v", before, got, want)
	}
	if !maps.Equal(before, p) {
		t.Fatal("input changed")
	}
	other := Solve(p)
	got.SetInt64(-1)
	if other == nil || other.Cmp(want) != 0 || !maps.Equal(before, p) {
		t.Fatal("second result is incorrect, shares storage or changed the input")
	}
}

func TestHandTrips(t *testing.T) {
	// For three entrances the trips take 16000, 22000 and 21600 ms.
	for n, ms := range []int64{0, 0, 16000, 59600, 142400, 276000, 472000} {
		p := trip(int64(n), 5, 4, 600, 700, 800, 1500)
		requireTrip(t, p, big.NewInt(ms))
	}
}

func TestTripSizes(t *testing.T) {
	for _, p := range []map[string]int64{
		trip(0, 2, 3, 550, 580, 610, 1500),
		trip(0, 12, 7, 850, 1000, 1200, 6500),
		trip(0, 9, 5, 690, 780, 940, 4700),
		trip(0, 3, 6, 830, 860, 1050, 2800),
	} {
		for n := int64(0); n < 50; n++ {
			p["n"] = n
			want := enumerate(p)
			if byDistance(p).Cmp(want) != 0 {
				t.Fatalf("distance control disagrees at %v", p)
			}
			requireTrip(t, p, want)
		}
		for _, n := range []int64{
			65535, 65536, 65537, 65538, 65539,
			1<<32 - 1, 1 << 32, 1<<32 + 1,
			999_999_999_997, 999_999_999_998, 999_999_999_999, 1_000_000_000_000,
		} {
			p["n"] = n
			requireTrip(t, p, byDistance(p))
		}
	}
}

func TestWordTransitions(t *testing.T) {
	p := trip(0, 12, 7, 850, 1000, 1200, 6500)
	for _, bit := range []uint{63, 64, 128, 129, 130, 131} {
		target := new(big.Int).Lsh(big.NewInt(1), bit)
		low, high := int64(0), int64(1_000_000_000_000)
		for high-low > 1 {
			mid := (low + high) / 2
			p["n"] = mid
			if byDistance(p).Cmp(target) < 0 {
				low = mid
			} else {
				high = mid
			}
		}
		p["n"] = low
		below := byDistance(p)
		requireTrip(t, p, below)
		p["n"] = high
		above := byDistance(p)
		requireTrip(t, p, above)
		if below.Cmp(target) >= 0 || above.Cmp(target) < 0 {
			t.Fatalf("control did not bracket bit %d", bit)
		}
	}
}
