package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

// The oracle advances one individual step at a time using a fresh snapshot.
// Only bounded test cases enter this loop.
func literalSmall(t *testing.T, state []int64, schedule [][][]int64, ticks int64) []int64 {
	t.Helper()
	n := len(state)
	x := make([]big.Int, n)
	for i, value := range state {
		x[i].SetInt64(value)
	}
	for tick := int64(0); tick < ticks; tick++ {
		step := schedule[tick%int64(len(schedule))]
		next := make([]big.Int, n)
		for i, row := range step {
			next[i].SetInt64(row[n])
			for j, c := range row[:n] {
				var term big.Int
				term.SetInt64(c)
				term.Mul(&term, &x[j])
				next[i].Add(&next[i], &term)
			}
			if !next[i].IsInt64() {
				t.Fatalf("small test exceeded int64 at step %d field %d", tick, i)
			}
		}
		x = next
	}
	want := make([]int64, n)
	for i := range x {
		want[i] = x[i].Int64()
	}
	return want
}

func requireExact(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []int64) {
	t.Helper()
	original := slices.Clone(state)
	got, ok := Try(state, schedule, ticks)
	if !ok || !slices.Equal(got, want) {
		t.Fatalf("start %v period %d ticks %d got %v ok %v want %v", original, len(schedule), ticks, got, ok, want)
	}
	if !slices.Equal(state, original) {
		t.Fatal("modified initial state")
	}
	got[0] = ^got[0]
	if !slices.Equal(state, original) {
		t.Fatal("output aliases initial state")
	}
}

func TestCheckedAgainstLiteral(t *testing.T) {
	r := rand.New(rand.NewSource(53177))
	// 768 schedules. Dense growth is limited to nine ticks, triangular
	// growth to 48, and signed copies and resets to 80.
	for n := 1; n <= 16; n++ {
		for period := 1; period <= 16; period++ {
			for family := 0; family < 3; family++ {
				state := make([]int64, n)
				for i := range state {
					state[i] = int64(r.Intn(31) - 15)
				}
				schedule := make([][][]int64, period)
				for k := range schedule {
					step := make([][]int64, n)
					perm := r.Perm(n)
					for i := range step {
						row := make([]int64, n+1)
						row[n] = int64(r.Intn(7) - 3)
						switch family {
						case 0:
							for j := range row[:n] {
								row[j] = int64(r.Intn(5) - 2)
							}
						case 1:
							row[i] = 1
							if i > 0 {
								row[i-1] = int64(r.Intn(3) - 1)
							}
						case 2:
							if r.Intn(6) != 0 {
								row[perm[i]] = int64(2*r.Intn(2) - 1)
							}
							row[n] = int64(r.Intn(2000001) - 1000000)
						}
						step[i] = row
					}
					schedule[k] = step
				}
				ticks := int64(1 + r.Intn([3]int{9, 48, 80}[family]))
				want := literalSmall(t, state, schedule, ticks)
				requireExact(t, state, schedule, ticks, want)
			}
		}
	}
}

func TestCheckedStepOrder(t *testing.T) {
	state := []int64{-5, 9}
	steps := [][][]int64{
		{{0, 1, 0}, {1, 0, 1}},
		{{2, 0, -3}, {1, 1, 0}},
		{{-1, 1, 3}, {0, 0, -4}},
	}
	for ticks := int64(0); ticks <= 43; ticks++ {
		requireExact(t, state, steps, ticks, literalSmall(t, state, steps, ticks))
	}
	want := []int64{0, 1, 0, 1, 0, 1, 2, 0, -3, 1, 1, 0, -1, 1, 3, 0, 0, -4}
	for _, step := range steps {
		for _, row := range step {
			if !slices.Equal(row, want[:len(row)]) {
				t.Fatal("modified schedule")
			}
			want = want[len(row):]
		}
	}
}

func TestCheckedLongSchedules(t *testing.T) {
	const horizon int64 = 1_000_000_000_000_000
	const q = horizon / 3
	swap := [][]int64{{0, 1, 0}, {1, 0, 0}}
	shift := [][]int64{{1, 0, 3}, {0, 1, -2}}
	// Each complete period subtracts two from x and adds three to y.
	requireExact(t, []int64{7, -11}, [][][]int64{swap, shift, swap}, horizon, []int64{-11 + 3*q, 7 - 2*q})

	alternating := [][][]int64{{{0, 1, 0}, {1, 0, 5}}}
	const half = horizon / 2
	requireExact(t, []int64{8, -2}, alternating, horizon, []int64{8 + 5*half, -2 + 5*half})
	requireExact(t, []int64{8, -2}, alternating, horizon-1, []int64{-2 + 5*(half-1), 8 + 5*half})

	reset := [][][]int64{{{0, 0, 5}, {1, 1, 0}}}
	requireExact(t, []int64{2, 3}, reset, horizon, []int64{5, 5 * horizon})
	fixed := [][][]int64{{{1_000_000, -999_999, 0}, {0, 1, 0}}}
	requireExact(t, []int64{-9, -9}, fixed, horizon, []int64{-9, -9})

	// Four steps bring every field back to its slot and add four.
	rotate := [][][]int64{{{0, 1, 0, 0, 0}, {0, 0, 1, 0, 0}, {0, 0, 0, 1, 0}, {1, 0, 0, 0, 4}}}
	requireExact(t, []int64{2, 4, 7, 3}, rotate, horizon, []int64{2 + horizon, 4 + horizon, 7 + horizon, 3 + horizon})

	// Each pair maps (x,y,z) to (y,z,x+6). Three pairs add six
	// everywhere. The last three steps are one more pair and a swap.
	ordered := [][][]int64{
		{{0, 1, 0, 0}, {1, 0, 0, 0}, {0, 0, 1, 0}},
		{{1, 0, 0, 0}, {0, 0, 1, 0}, {0, 1, 0, 6}},
	}
	const shiftAll = horizon - 4
	requireExact(t, []int64{5, -4, 7}, ordered, horizon-1, []int64{7 + shiftAll, -4 + shiftAll, 11 + shiftAll})

	const m int64 = 3_000_000_000
	triangle := [][][]int64{{{1, 0, 1}, {1, 1, 1_000_000}}}
	requireExact(t, []int64{0, 0}, triangle, m, []int64{m, 1_000_000*m + (m/2)*(m-1)})
}

func TestCheckedCancellation(t *testing.T) {
	const periods int64 = 1_000_000_000_000
	const scale int64 = 999_999
	// The first two fields maintain x-y = 1. A three-cycle in the
	// other fields forces powering, whose large products must cancel.
	chain := [][][]int64{{
		{1 + scale, -scale, 0, 0, 0, 0},
		{scale, 1 - scale, 0, 0, 0, 0},
		{0, 0, 0, 1, 0, 0},
		{0, 0, 0, 0, 1, 0},
		{0, 0, 1, 0, 0, 0},
	}}
	requireExact(t, []int64{1, 0, 2, 3, 5}, chain, periods, []int64{1 + scale*periods, scale * periods, 3, 5, 2})

	// A final partial step forms two individually oversized products.
	pair := [][][]int64{
		{{1, 0, 0, 0}, {0, 1, 0, 0}, {1_000_000, -1_000_000, 1, 0}},
		{{1, 0, 0, 1_000_000}, {0, 1, 0, 1_000_000}, {0, 0, 1, 1}},
	}
	const end = 2 + periods*1_000_000
	requireExact(t, []int64{2, 2, -5}, pair, 2*periods+1, []int64{end, end, periods - 5})
}

func TestCheckedLimits(t *testing.T) {
	double := [][][]int64{{{2, 0}}}
	requireExact(t, []int64{-1}, double, 63, []int64{-1 << 63})
	requireExact(t, []int64{0}, [][][]int64{{{2, 1}}}, 63, []int64{1<<63 - 1})
	for _, tc := range []struct{ start, ticks int64 }{{1, 63}, {-1, 64}, {1, 1_000_000_000_000_000}} {
		if got, ok := Try([]int64{tc.start}, double, tc.ticks); ok || got != nil {
			t.Fatalf("expected decline for %v, got %v %v", tc, got, ok)
		}
	}
}

func TestCheckedUnusedGrowth(t *testing.T) {
	// The first coordinate stays zero although its operator quickly grows
	// out of range. Other coordinates have period three.
	state := []int64{0, 2, 3, 5}
	steps := [][][]int64{{
		{1_000_000, 0, 0, 0, 0},
		{0, 0, 1, 0, 0},
		{0, 0, 0, 1, 0},
		{0, 1, 0, 0, 0},
	}}
	for _, ticks := range []int64{17, 73, 256} {
		requireExact(t, state, steps, ticks, literalSmall(t, state, steps, ticks))
	}
}

func TestCheckedDotAtWordEdges(t *testing.T) {
	// Composite operators can reach the signed endpoints even when the
	// initial schedule contains small coefficients.
	edges := []int64{-1 << 63, -1<<63 + 1, -1<<31 - 1, -1 << 31, -1, 0, 1, 1<<31 - 1, 1 << 31, 1<<63 - 1}
	for _, a := range edges {
		for _, b := range edges {
			for _, c := range edges {
				var want big.Int
				want.Mul(big.NewInt(a), big.NewInt(b))
				want.Add(&want, big.NewInt(c))
				got, ok := dot([]int64{a, c}, []int64{b})
				if ok != want.IsInt64() || ok && got != want.Int64() {
					t.Fatalf("%d * %d + %d got %d ok %v want %s", a, b, c, got, ok, want.String())
				}
			}
		}
	}
	var row [17]int64
	var x [16]int64
	for i := range x {
		row[i] = 1<<63 - 1
		x[i] = -1 << 63
	}
	if _, ok := dot(row[:], x[:]); ok {
		t.Fatal("accepted oversized sum of sixteen products")
	}
	for i := 8; i < 16; i++ {
		row[i] = -row[i]
	}
	for _, c := range edges {
		row[16] = c
		if got, ok := dot(row[:], x[:]); !ok || got != c {
			t.Fatalf("cancelled sum got %d ok %v want %d", got, ok, c)
		}
	}
}
