package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

// Direct simultaneous updates for short examples only.
func literalReference(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	old := make([]*big.Int, len(state))
	for i, x := range state {
		old[i] = big.NewInt(x)
	}
	for k := int64(0); k < ticks; k++ {
		next := make([]*big.Int, len(state))
		for i, eq := range schedule[k%int64(len(schedule))] {
			sum := big.NewInt(eq[len(state)])
			for j, v := range old {
				term := new(big.Int).Mul(big.NewInt(eq[j]), v)
				sum.Add(sum, term)
			}
			next[i] = sum
		}
		old = next
	}
	return old
}

func requireAdvance(t *testing.T, state []int64, schedule [][][]int64, ticks int64, expected []*big.Int) {
	t.Helper()
	original := slices.Clone(state)
	saved := make([][][]int64, len(schedule))
	for i, step := range schedule {
		saved[i] = make([][]int64, len(step))
		for j, eq := range step {
			saved[i][j] = slices.Clone(eq)
		}
	}

	got, ok := Advance(state, schedule, ticks)
	if !ok || len(got) != len(expected) {
		t.Fatalf("unexpected decline or length after %d steps, got %v", ticks, got)
	}
	if !slices.Equal(original, state) {
		t.Fatal("input state changed")
	}
	for i, step := range saved {
		if len(step) != len(schedule[i]) {
			t.Fatal("schedule dimensions changed")
		}
		for j, eq := range step {
			if !slices.Equal(eq, schedule[i][j]) {
				t.Fatalf("step %d row %d changed", i, j)
			}
		}
	}
	for i, want := range expected {
		if got[i] == nil || got[i].Cmp(want) != 0 {
			t.Fatalf("tick %d field %d got %v, want %v for %v under %v", ticks, i, got[i], want, state, schedule)
		}
		for j := 0; j < i; j++ {
			if got[i] == got[j] {
				t.Fatalf("fields %d and %d share a result", i, j)
			}
		}
	}
}

func TestLiteralSchedules(t *testing.T) {
	gen := rand.New(rand.NewSource(75391))
	for trial := 0; trial < 360; trial++ {
		d := 1 + gen.Intn(6)
		state := make([]int64, d)
		for j := range state {
			state[j] = int64(gen.Intn(201) - 100)
		}
		schedule := make([][][]int64, 1+gen.Intn(7))
		for k := range schedule {
			step := make([][]int64, d)
			for i := range step {
				eq := make([]int64, d+1)
				if gen.Intn(8) != 0 {
					for j := 0; j < d; j++ {
						if gen.Intn(3) != 0 {
							eq[j] = int64(gen.Intn(7) - 3)
						}
					}
				}
				eq[d] = int64(gen.Intn(21) - 10)
				step[i] = eq
			}
			schedule[k] = step
		}
		n := int64(gen.Intn(51))
		requireAdvance(t, state, schedule, n, literalReference(state, schedule, n))
	}
}

func TestPartialAndSimultaneous(t *testing.T) {
	state := []int64{-11, 7, 3}
	schedule := [][][]int64{
		{{0, 1, 0, -2}, {1, 0, 0, 3}, {-1, 0, 1, 0}},
		{{0, 0, 0, -4}, {0, 1, -1, 0}, {0, 0, -1, 0}},
		{{1, -1, 1, 2}, {1, 0, 0, 0}, {1, -1, 0, 7}},
	}
	for n := int64(0); n < 32; n++ {
		requireAdvance(t, state, schedule, n, literalReference(state, schedule, n))
	}
}

func TestLongClosedForms(t *testing.T) {
	const n int64 = 1_000_000_000_000_000
	// Add the old x to y, then increment x.
	sum := new(big.Int).Mul(big.NewInt(n), big.NewInt(n-1))
	sum.Rsh(sum, 1)
	requireAdvance(t, []int64{0, 0}, [][][]int64{{{1, 0, 1}, {1, 1, 0}}}, n, []*big.Int{big.NewInt(n), sum})

	// Two swaps and a shift give (x+1,y-3) per period, followed by one swap.
	schedule := [][][]int64{
		{{0, 1, 2}, {1, 0, -3}},
		{{0, 1, 0}, {1, 0, 0}},
		{{1, 0, 4}, {0, 1, -5}},
	}
	q := n / 3
	requireAdvance(t, []int64{5, -7}, schedule, n, []*big.Int{big.NewInt(-3*q - 5), big.NewInt(q + 2)})

	// A growing displacement and a simultaneous constant reset.
	displacement := new(big.Int).Mul(big.NewInt(n), big.NewInt(-1_000_000))
	requireAdvance(t, []int64{0, 2}, [][][]int64{{{1, 0, -1_000_000}, {0, 0, -9}}}, n,
		[]*big.Int{displacement, big.NewInt(-9)})

	state := make([]int64, 16)
	step := make([][]int64, 16)
	expected := make([]*big.Int, 16)
	const ticks int64 = n - 7
	for i := range state {
		state[i] = int64(i)
		step[i] = make([]int64, 17)
		step[i][(i+3)%16] = 1
		step[i][16] = 3
		expected[i] = big.NewInt((int64(i)+3*ticks)%16 + 3*ticks)
	}
	requireAdvance(t, state, [][][]int64{step}, ticks, expected)
}

func TestGrowthBoundary(t *testing.T) {
	doubler := [][][]int64{{{2, 0}}}
	high := new(big.Int).Lsh(big.NewInt(1), 4095)
	requireAdvance(t, []int64{1}, doubler, 4095, []*big.Int{high})
	for _, pair := range [][2]int64{{1, 1_000_000_000_000_000}, {0, 4096}, {-2, 4095}} {
		if got, ok := Advance([]int64{pair[0]}, doubler, pair[1]); ok || got != nil {
			t.Fatalf("expected safe decline for initial %d and %d steps", pair[0], pair[1])
		}
	}

	// The two steps compose to 2I. The residual step preserves equal
	// inputs but its individual products exceed the completed entry limit.
	const m = 100_000
	shear := [][][]int64{
		{{1 + m, -m, 0}, {m, 1 - m, 0}},
		{{2 - 2*m, 2 * m, 0}, {-2 * m, 2 + 2*m, 0}},
	}
	requireAdvance(t, []int64{1, 1}, shear, 8191, []*big.Int{high, high})
}

func TestCancellationInLastSquare(t *testing.T) {
	// P has two identical rows (15,-14), so P^2=P. When squaring
	// 64536^128 P, the first product exceeds 4096 bits but the sum fits.
	const scale = 64_536
	schedule := [][][]int64{{{15 * scale, -14 * scale, 0}, {15 * scale, -14 * scale, 0}}}
	state := []int64{1, 1}
	expected := literalReference(state, schedule, 256)
	term := new(big.Int).Mul(expected[0], big.NewInt(225))
	entry := new(big.Int).Mul(expected[0], big.NewInt(15))
	if term.BitLen() <= 4096 || entry.BitLen() > 4096 {
		t.Fatal("invalid cancellation example")
	}
	requireAdvance(t, state, schedule, 256, expected)
}

func TestSignedAndReusedCells(t *testing.T) {
	// A negative product of magnitude 2^63 must leave the small path.
	signed := [][][]int64{{{-2, 0}}}
	for _, n := range []int64{62, 63, 64, 127} {
		requireAdvance(t, []int64{1}, signed, n, literalReference([]int64{1}, signed, n))
	}

	// Grow both fields before a reset and a shift replace the large entries.
	state := []int64{-1_000_000, 1_000_000}
	schedule := make([][][]int64, 16)
	for i := 0; i < 14; i++ {
		schedule[i] = [][]int64{{1_000_000, 0, -1}, {0, -1_000_000, 1}}
	}
	schedule[14] = [][]int64{{0, 0, -13}, {0, 0, 27}}
	schedule[15] = [][]int64{{1, 0, -9}, {0, 1, 5}}
	for _, n := range []int64{15, 16, 31, 32, 45, 79} {
		requireAdvance(t, state, schedule, n, literalReference(state, schedule, n))
	}
}
