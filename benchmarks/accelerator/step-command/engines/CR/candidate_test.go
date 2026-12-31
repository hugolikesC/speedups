package engine

import (
	"math/big"
	"slices"
	"testing"
)

// Replay only tiny schedules, with a distinct destination for every step.
func referenceCR(t *testing.T, state []int64, schedule [][][]int64, ticks int64) []int64 {
	t.Helper()
	if ticks > 512 {
		t.Fatal("literal reference requires a short run")
	}
	values := make([]big.Int, len(state))
	for i, v := range state {
		values[i].SetInt64(v)
	}
	for k := int64(0); k < ticks; k++ {
		step := schedule[k%int64(len(schedule))]
		next := make([]big.Int, len(values))
		for i, row := range step {
			next[i].SetInt64(row[len(values)])
			for j := range values {
				var term big.Int
				term.SetInt64(row[j])
				term.Mul(&term, &values[j])
				next[i].Add(&next[i], &term)
			}
		}
		values = next
	}
	out := make([]int64, len(values))
	for i := range out {
		if !values[i].IsInt64() {
			t.Fatal("test result outside the checked domain")
		}
		out[i] = values[i].Int64()
	}
	return out
}

func expectCR(t *testing.T, state []int64, steps [][][]int64, ticks int64, want []int64) {
	t.Helper()
	initial := slices.Clone(state)
	before := make([][][]int64, len(steps))
	for s, step := range steps {
		for _, row := range step {
			before[s] = append(before[s], slices.Clone(row))
		}
	}
	got, ok := Try(state, steps, ticks)
	if !ok || !slices.Equal(got, want) {
		t.Fatalf("after %d ticks from %v got %v and %v, want %v", ticks, initial, got, ok, want)
	}
	got[0] ^= 1
	if !slices.Equal(state, initial) {
		t.Fatal("changed or aliased the initial fields")
	}
	for i := range before {
		for j := range before[i] {
			if !slices.Equal(before[i][j], steps[i][j]) {
				t.Fatal("changed or aliased a step")
			}
		}
	}
}

func TestCRSmallSchedules(t *testing.T) {
	seed := int64(193)
	draw := func(limit int64) int64 {
		seed = (seed * 48271) % 2147483647
		return seed % limit
	}
	for trial := 0; trial < 384; trial++ {
		// At most 11 dense steps, with each row's absolute sum at most 16
		// before adding a bias of magnitude at most five.
		d, p := 1+int(draw(8)), 1+int(draw(11))
		state := make([]int64, d)
		for i := range state {
			state[i] = draw(15) - 7
		}
		steps := make([][][]int64, p)
		for s := range steps {
			step := make([][]int64, d)
			for i := range step {
				row := make([]int64, d+1)
				if (s+i+trial)%9 != 0 {
					for j := 0; j < d; j++ {
						row[j] = draw(5) - 2
					}
				}
				row[d] = draw(11) - 5
				step[i] = row
			}
			steps[s] = step
		}
		ticks := int64(trial % 12)
		expectCR(t, state, steps, ticks, referenceCR(t, state, steps, ticks))
	}
}

func TestCRSignedPermutationsAndTails(t *testing.T) {
	for i := 0; i < 64; i++ {
		d, p := 1+i%16, 1+(i*7+i/16)%16
		v := make([]int64, d)
		for k := range v {
			v[k] = int64(k*k - 4*i)
		}
		steps := make([][][]int64, p)
		for j := range steps {
			for k := 0; k < d; k++ {
				row := make([]int64, d+1)
				row[(k+j+1)%d] = int64(1 - 2*((i+j+k)%2))
				row[d] = int64(k - 3*j)
				steps[j] = append(steps[j], row)
			}
		}
		ticks := int64(p*(13+i%10) + p - 1)
		expectCR(t, v, steps, ticks, referenceCR(t, v, steps, ticks))
	}
}

func TestCRCoupledTotals(t *testing.T) {
	// Upper triangular steps keep these longer runs polynomial while mixing
	// many columns. Use a different tail and sign pattern for each schedule.
	for trial := 0; trial < 32; trial++ {
		d, period := 3+trial%4, 1+trial%5
		state := make([]int64, d)
		for i := range state {
			state[i] = int64(7 - 3*i)
		}
		steps := make([][][]int64, period)
		for s := range steps {
			for i := 0; i < d; i++ {
				row := make([]int64, d+1)
				row[i] = 1
				for j := i + 1; j <= d; j++ {
					row[j] = int64((i*3+j+s*2+trial)%5 - 2)
				}
				steps[s] = append(steps[s], row)
			}
		}
		ticks := int64(89 + trial)
		expectCR(t, state, steps, ticks, referenceCR(t, state, steps, ticks))
	}
}

func TestCRSimultaneousReset(t *testing.T) {
	state := []int64{4, 9}
	steps := [][][]int64{
		{{0, 1, 3}, {1, 0, -5}},
		{{0, 0, -1}, {-1, 0, 2}},
		{{1, 0, 2}, {0, 1, -4}},
	}
	for k, want := range [][]int64{{4, 9}, {12, -1}, {-1, -10}, {1, -14}, {-11, -4}} {
		expectCR(t, state, steps, int64(k), want)
	}
}

func TestCRLongTrajectories(t *testing.T) {
	const ticks int64 = 1_000_000_000_000_000
	// Three steps translate by (9,-1). One step remains.
	q := ticks / 3
	expectCR(t, []int64{5, -11}, [][][]int64{
		{{0, 1, 1}, {1, 0, -3}},
		{{0, 1, 5}, {1, 0, 2}},
		{{1, 0, 7}, {0, 1, -4}},
	}, ticks, []int64{-10 - q, 2 + 9*q})
	// A pair of swaps translates both coordinates by one.
	expectCR(t, []int64{8, -5}, [][][]int64{{{0, 1, 3}, {1, 0, -2}}},
		ticks, []int64{8 + ticks/2, -5 + ticks/2})
	// An expanding coefficient fixes zero. A reset creates a transient.
	expectCR(t, []int64{0, -8, 71}, [][][]int64{{
		{1_000_000, 0, 0, 0}, {0, 1, 0, 12}, {0, 3, 0, 2},
	}}, ticks, []int64{0, -8 + 12*ticks, 3*(-8+12*(ticks-1)) + 2})
	// The first two steps cancel at this fixed state. The final prefix matters.
	expectCR(t, []int64{2}, [][][]int64{{{5, 3}}, {{0, 2}}, {{1, 0}}}, ticks, []int64{13})
}

func TestCRLongRotatingTranslation(t *testing.T) {
	// First add one at coordinate zero, rotate left, then increment all.
	// In seven periods each field receives the extra one exactly once.
	const ticks int64 = 1_000_000_000_000_000
	state := []int64{7, -8, 3, 41, -5, 2, 17}
	steps := make([][][]int64, 3)
	for i := range state {
		a, b, c := make([]int64, 8), make([]int64, 8), make([]int64, 8)
		a[i], b[(i+1)%7], c[i], c[7] = 1, 1, 1, 1
		if i == 0 {
			a[7] = 1
		}
		steps[0] = append(steps[0], a)
		steps[1] = append(steps[1], b)
		steps[2] = append(steps[2], c)
	}
	q := ticks / 3
	want := make([]int64, 7)
	for k := range want {
		want[k] = state[(int64(k)+q)%7] + q + q/7
		if int64(k) >= 7-q%7 {
			want[k]++
		}
	}
	want[0]++ // The last, incomplete period contains just the first step.
	expectCR(t, state, steps, ticks, want)
}

func TestCRGrowthAndLimits(t *testing.T) {
	const limit int64 = 1 << 32
	triangle := [][][]int64{{{1, 0, 1}, {1, 1, 0}}}
	expectCR(t, []int64{0, 0}, triangle, limit, []int64{limit, (limit / 2) * (limit - 1)})
	expectCR(t, []int64{1}, [][][]int64{{{-2, 0}}}, 63, []int64{-1 << 63})
	expectCR(t, []int64{0}, [][][]int64{{{2, 1}}}, 63, []int64{1<<63 - 1})
	for _, ticks := range []int64{63, 64, 1_000_000_000_000_000} {
		if got, ok := Try([]int64{1}, [][][]int64{{{2, 0}}}, ticks); ok || got != nil {
			t.Fatalf("accepted a positive power outside int64 at %d", ticks)
		}
	}
	if got, ok := Try([]int64{0, 0}, triangle, limit+1); ok || got != nil {
		t.Fatal("accepted a triangular number outside int64")
	}
}

func TestCRUnusedGrowingCoordinate(t *testing.T) {
	// The last coordinate doubles from zero. Powers of the transformation
	// exceed int64 even though the other entries just rotate.
	for _, d := range []int{7, 8} {
		state := make([]int64, d+1)
		step := make([][]int64, d+1)
		for i := 0; i < d; i++ {
			state[i] = int64(i*i + 1)
			step[i] = make([]int64, d+2)
			step[i][(i+1)%d] = 1
		}
		step[d] = make([]int64, d+2)
		step[d][d] = 2
		steps := [][][]int64{step}
		expectCR(t, state, steps, 100, referenceCR(t, state, steps, 100))
		if d == 8 {
			expectCR(t, state, steps, 1_000_000_000_000_000, slices.Clone(state))
		}
	}
}

func TestCRCheckedProducts(t *testing.T) {
	values := []int64{-1 << 63, -1<<63 + 1, -3037000500, -3037000499, -2, -1, 0, 1, 2,
		3037000499, 3037000500, 1<<63 - 2, 1<<63 - 1}
	for _, a := range values {
		for _, b := range values {
			product := new(big.Int).Mul(big.NewInt(a), big.NewInt(b))
			for _, base := range values {
				want := new(big.Int).Add(product, big.NewInt(base))
				got, ok := madd(base, a, b)
				if (ok && (!want.IsInt64() || got != want.Int64())) ||
					(!ok && product.IsInt64() && want.IsInt64()) {
					t.Fatalf("checked %d + %d * %d gave %d and %v, exact %v", base, a, b, got, ok, want)
				}
			}
		}
	}
}
