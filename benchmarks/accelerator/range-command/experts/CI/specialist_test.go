package expert

import (
	"math/big"
	"testing"
)

// Enumerate placements in physical order. Only used on rails of at most
// sixteen marks, where every total and finite difference fits in int64.
func literalWork(n, drag, stiffness int64) int64 {
	var total int64
	for start := int64(0); start < n; start++ {
		for contact := start + 1; contact < n; contact++ {
			for release := contact + 1; release < n; release++ {
				for finish := release + 1; finish < n; finish++ {
					length := finish - start
					spring := release - contact
					total += 2*drag*length + stiffness*spring*spring
				}
			}
		}
	}
	return total
}

// Four successive prefix sums of a quadratic have degree at most six.
// Recover the polynomial from seven literal totals in the binomial basis.
func interpolatedWork(n, drag, stiffness int64) *big.Int {
	var differences [7]int64
	for i := range differences {
		differences[i] = literalWork(int64(i), drag, stiffness)
	}
	var total, term big.Int
	for k := range differences {
		term.Binomial(n, int64(k))
		term.Mul(&term, big.NewInt(differences[0]))
		total.Add(&total, &term)
		for i := 0; i+1 < len(differences)-k; i++ {
			differences[i] = differences[i+1] - differences[i]
		}
	}
	return &total
}

func checkFixture(t *testing.T, n, drag, stiffness int64, want *big.Int) {
	t.Helper()
	params := map[string]int64{"n": n, "drag": drag, "stiffness": stiffness}
	verify := func() *big.Int {
		t.Helper()
		got := Solve(params)
		if len(params) != 3 || params["n"] != n || params["drag"] != drag || params["stiffness"] != stiffness {
			t.Fatalf("input changed for n=%d drag=%d stiffness=%d to %v", n, drag, stiffness, params)
		}
		if _, ok := params["n"]; !ok {
			t.Fatal("missing n after Solve")
		}
		if got == nil || got.Cmp(want) != 0 {
			t.Fatalf("n=%d drag=%d stiffness=%d gave %v, want %v", n, drag, stiffness, got, want)
		}
		return got
	}
	first := verify()
	second := verify()
	first.SetBit(first, 0, 1-first.Bit(0))
	if first == second || second.Cmp(want) != 0 {
		t.Fatalf("results share storage for %v", params)
	}
}

func TestFixtureSmall(t *testing.T) {
	for n := int64(0); n <= 16; n++ {
		for _, pair := range [][2]int64{{30, 2}, {750, 75}, {167, 38}} {
			drag, stiffness := pair[0], pair[1]
			want := big.NewInt(literalWork(n, drag, stiffness))
			if interpolatedWork(n, drag, stiffness).Cmp(want) != 0 {
				t.Fatalf("independent interpolation disagrees for n=%d", n)
			}
			checkFixture(t, n, drag, stiffness, want)
		}
	}
}

func TestFixtureWordBoundaries(t *testing.T) {
	for _, center := range []int64{751, 2048, 1 << 21, 1 << 24, 1 << 32, 1 << 36} {
		for n := center - 3; n <= center+3; n++ {
			checkFixture(t, n, 750, 75, interpolatedWork(n, 750, 75))
		}
	}
}

func TestFixtureLong(t *testing.T) {
	// Thirty consecutive lengths cover both parities and all combinations
	// of residues modulo three and five.
	const limit int64 = 1_000_000_000_000
	for n := limit - 29; n <= limit; n++ {
		for _, pair := range [][2]int64{{30, 2}, {30, 75}, {750, 2}, {750, 75}, {431, 37}} {
			drag, stiffness := pair[0], pair[1]
			checkFixture(t, n, drag, stiffness, interpolatedWork(n, drag, stiffness))
		}
	}
}
