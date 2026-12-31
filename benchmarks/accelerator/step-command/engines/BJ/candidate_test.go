package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

// Only used on small tick counts. Each row reads the previous snapshot.
func checkedReference(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	current := make([]*big.Int, len(state))
	for i, v := range state {
		current[i] = big.NewInt(v)
	}
	for tick := int64(0); tick < ticks; tick++ {
		next := make([]*big.Int, len(state))
		for i, row := range schedule[tick%int64(len(schedule))] {
			sum := big.NewInt(row[len(state)])
			for j, v := range current {
				if row[j] != 0 {
					term := new(big.Int).Mul(big.NewInt(row[j]), v)
					sum.Add(sum, term)
				}
			}
			next[i] = sum
		}
		current = next
	}
	return current
}

func requireChecked(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []int64) {
	t.Helper()
	original := slices.Clone(state)
	frozen := make([][][]int64, len(schedule))
	for i, step := range schedule {
		frozen[i] = make([][]int64, len(step))
		for j, row := range step {
			frozen[i][j] = slices.Clone(row)
		}
	}
	got, ok := Try(state, schedule, ticks)
	if !ok || !slices.Equal(got, want) {
		t.Fatalf("state %v schedule %v ticks %d got %v, %t want %v", original, frozen, ticks, got, ok, want)
	}
	got[0] ^= 1
	if !slices.Equal(state, original) {
		t.Fatal("state changed or shared with output")
	}
	for i, step := range schedule {
		for j, row := range step {
			if !slices.Equal(row, frozen[i][j]) {
				t.Fatal("schedule changed or shared with output")
			}
		}
	}
}

func checkLiteralCase(t *testing.T, state []int64, schedule [][][]int64, ticks int64) {
	t.Helper()
	want := make([]int64, len(state))
	for i, v := range checkedReference(state, schedule, ticks) {
		if !v.IsInt64() {
			t.Fatalf("unbounded test generator produced %v", v)
		}
		want[i] = v.Int64()
	}
	requireChecked(t, state, schedule, ticks, want)
}

func TestCheckedSchedules(t *testing.T) {
	rng := rand.New(rand.NewSource(5302))
	for trial := 0; trial < 320; trial++ {
		d := 1 + rng.Intn(6)
		state := make([]int64, d)
		for j := range state {
			state[j] = int64(rng.Intn(41) - 20)
		}
		steps := make([][][]int64, 1+trial%16)
		for k := range steps {
			steps[k] = make([][]int64, d)
			for i := range steps[k] {
				row := make([]int64, d+1)
				for j := 0; j < d; j++ {
					row[j] = int64(rng.Intn(5) - 2)
				}
				row[d] = int64(rng.Intn(41) - 20)
				steps[k][i] = row
			}
		}
		// At most 14 steps, with absolute row growth bounded by 12*x + 20.
		checkLiteralCase(t, state, steps, int64(trial%15))
	}
	// Upper triangular steps generally do not commute. Use enough periods
	// to reach binary powering, with only polynomial growth.
	for trial := 0; trial < 48; trial++ {
		d := 3 + rng.Intn(3)
		steps := make([][][]int64, 1+rng.Intn(5))
		for k := range steps {
			steps[k] = make([][]int64, d)
			for i := range steps[k] {
				row := make([]int64, d+1)
				row[i] = 1
				for j := i + 1; j <= d; j++ {
					row[j] = int64(rng.Intn(3) - 1)
				}
				steps[k][i] = row
			}
		}
		checkLiteralCase(t, make([]int64, d), steps, int64(181+rng.Intn(270)))
	}
}

func TestCheckedSimultaneous(t *testing.T) {
	state := []int64{19, -32}
	steps := [][][]int64{
		{{0, 1, 0}, {1, 0, 0}},
		{{0, 0, -4}, {1, -1, 3}},
		{{1, 1, 0}, {0, -1, -7}},
	}
	for _, ticks := range []int64{0, 1, 2, 3, 4, 8, 63, 64, 65, 97, 98, 99, 100} {
		checkLiteralCase(t, state, steps, ticks)
	}
}

func TestCheckedWideRows(t *testing.T) {
	// Reach exactly 2^39 in all fields, then use every term in the fast
	// row bound. Opposite signs cancel on the following checked step.
	const d = 16
	state := make([]int64, d)
	steps := [][][]int64{make([][]int64, d), make([][]int64, d), make([][]int64, d)}
	for i := range state {
		state[i] = 1 << 19
		for k := range steps {
			steps[k][i] = make([]int64, d+1)
		}
		steps[0][i][i], steps[0][i][(i+1)%d] = 1<<19, 1<<19
		for j := 0; j <= d; j++ {
			steps[1][i][j] = int64(1-2*(i%2)) * 1_000_000
			if j < d {
				steps[2][i][j] = 1
			}
		}
	}
	for _, ticks := range []int64{2, 3, 99} {
		checkLiteralCase(t, state, steps, ticks)
	}
}

func TestCheckedLong(t *testing.T) {
	const n int64 = 1_000_000_000_000_000
	// A full period adds (4,-3). The residual swap uses both old fields.
	steps := [][][]int64{
		{{0, 1, 2}, {1, 0, -1}},
		{{0, 1, 3}, {1, 0, 1}},
		{{1, 0, 2}, {0, 1, -6}},
	}
	const q = n / 3
	requireChecked(t, []int64{-7, 4}, steps, n, []int64{6 - 3*q, 4*q - 8})

	// Every five steps restore the order and add seven to each slot.
	// The checkpoint at step seven leaves three steps to replay.
	five := [][][]int64{{
		{0, 1, 0, 0, 0, 1}, {0, 0, 1, 0, 0, 2}, {0, 0, 0, 1, 0, -5},
		{0, 0, 0, 0, 1, 8}, {1, 0, 0, 0, 0, 1},
	}}
	const gain = 7 * (n / 5)
	requireChecked(t, []int64{4, 3, 2, 1, 0}, five, n, []int64{gain + 4, gain + 3, gain + 2, gain + 1, gain})

	// An unused growing coordinate makes full matrix powers unsafe.
	// A reset leaves a constant drift starting at the second step.
	reset := [][][]int64{{{1_000_000, 0, 0, 0}, {0, 0, 0, -11}, {0, 1, 1, 3}}}
	requireChecked(t, []int64{0, 99, 5}, reset, n, []int64{0, -11, 107 - 8*(n-1)})

	// The transient contributes 10^18, then the net translation is -10^19.
	for _, sign := range []int64{1, -1} {
		drift := [][][]int64{{{0, 0, 0, 0}, {1_000_000, 0, 0, 0}, {0, 1_000_000, 1, -10_000 * sign}}}
		requireChecked(t, []int64{sign * 1_000_000, 0, 0}, drift, n, []int64{0, 0, sign * (-9_000_000_000_000_000_000)})
	}

	// Disjoint rotations have joint order 35, longer than the probe.
	// Each rotation also adds a constant to every slot in its block.
	const d = 12
	rotate := make([][]int64, d)
	state, want := make([]int64, d), make([]int64, d)
	for j := range state {
		state[j] = int64(j*j - 13)
	}
	for j := range state {
		start, length, add := 0, 5, int64(1)
		if j >= 5 {
			start, length, add = 5, 7, -2
		}
		row := make([]int64, d+1)
		row[start+(j-start+1)%length], row[d] = 1, add
		rotate[j] = row
		want[j] = state[start+(j-start+int(n%int64(length)))%length] + n*add
	}
	requireChecked(t, state, [][][]int64{rotate}, n, want)
}

func TestCheckedGrowth(t *testing.T) {
	double := [][][]int64{{{2, 0}}}
	requireChecked(t, []int64{-1}, double, 63, []int64{-1 << 63})
	for _, tc := range []struct{ x, ticks int64 }{
		{1, 63}, {-1, 64}, {1, 1_000_000_000_000_000},
	} {
		if got, ok := Try([]int64{tc.x}, double, tc.ticks); ok || got != nil {
			t.Fatalf("accepted doubling of %d for %d steps", tc.x, tc.ticks)
		}
	}
	const n int64 = 1_000_000_000_000_000
	for _, sign := range []int64{-1, 1} {
		safe := [][][]int64{{{1, sign * 9223}}}
		requireChecked(t, []int64{0}, safe, n, []int64{sign * 9223 * n})
		overflow := [][][]int64{{{1, sign * 9224}}}
		if got, ok := Try([]int64{0}, overflow, n); ok || got != nil {
			t.Fatal("accepted an overflowing translation")
		}
	}
}

func TestCheckedLimits(t *testing.T) {
	bounds := []int64{-1 << 63, -1<<63 + 1, -1 << 62, -1<<31 - 1, -1 << 31, -3, -2, -1, 0, 1, 2, 3, 1 << 31, 1<<31 + 1, 1 << 62, 1<<63 - 2, 1<<63 - 1}
	for _, a := range bounds {
		for _, b := range bounds {
			x, y := big.NewInt(a), big.NewInt(b)
			check := func(op string, want *big.Int, got int64, ok bool) {
				if want.IsInt64() != ok || (ok && want.Int64() != got) {
					t.Fatalf("%d %s %d got %d, %t want %v", a, op, b, got, ok, want)
				}
			}
			v, ok := checkedSum(a, b)
			check("+", new(big.Int).Add(x, y), v, ok)
			v, ok = checkedDiff(a, b)
			check("-", new(big.Int).Sub(x, y), v, ok)
			v, ok = checkedProduct(a, b)
			check("*", new(big.Int).Mul(x, y), v, ok)
		}
	}
}
