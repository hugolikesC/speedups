package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

// Each row reads the full old state. This oracle only sees short runs.
func literal(state []int64, schedule [][][]int64, ticks int64) []int64 {
	n := len(state)
	x, y := make([]big.Int, n), make([]big.Int, n)
	for i, a := range state {
		x[i].SetInt64(a)
	}
	var term, coefficient big.Int
	for k := int64(0); k < ticks; k++ {
		step := schedule[k%int64(len(schedule))]
		for i, row := range step {
			y[i].SetInt64(row[n])
			for j, a := range row[:n] {
				coefficient.SetInt64(a)
				term.Mul(&coefficient, &x[j])
				y[i].Add(&y[i], &term)
			}
		}
		x, y = y, x
	}
	out := make([]int64, n)
	for i := range x {
		if !x[i].IsInt64() {
			panic("small reference exceeded its bound")
		}
		out[i] = x[i].Int64()
	}
	return out
}

func expect(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []int64) {
	t.Helper()
	got, ok := Try(state, schedule, ticks)
	if !ok || !slices.Equal(got, want) {
		t.Fatalf("state %v schedule %v ticks %d got %v ok %v want %v", state, schedule, ticks, got, ok, want)
	}
}

func decline(t *testing.T, state []int64, schedule [][][]int64, ticks int64) {
	t.Helper()
	if got, ok := Try(state, schedule, ticks); ok || got != nil {
		t.Fatalf("wanted nil and false at %d, got %v and %v", ticks, got, ok)
	}
}

func TestShortSchedules(t *testing.T) {
	rng := rand.New(rand.NewSource(749))
	for trial := 0; trial < 640; trial++ {
		d, p := 1+rng.Intn(6), 1+rng.Intn(8)
		ticks := int64(trial % 15)
		if trial >= 512 {
			d, p = 1+rng.Intn(16), 1+rng.Intn(16)
			ticks = int64((6+rng.Intn(8))*p + rng.Intn(p))
		} else if trial >= 384 {
			// Longer bounded products, including partial final periods.
			d, p = 1+rng.Intn(4), 1+rng.Intn(8)
			ticks = int64((7+rng.Intn(19))*p + rng.Intn(p))
		}
		x := make([]int64, d)
		for i := range x {
			x[i] = int64(rng.Intn(11) - 5)
		}
		s := make([][][]int64, p)
		for k := range s {
			s[k] = make([][]int64, d)
			for i := range s[k] {
				row := make([]int64, d+1)
				row[d] = int64(rng.Intn(13) - 6)
				switch {
				case trial < 384:
					// Absolute row sum at most 12 for at most 14 steps.
					for j := 0; j < d; j++ {
						row[j] = int64(rng.Intn(5) - 2)
					}
				case trial < 512:
					// Upper triangular with diagonals in {-1,0,1}.
					row[i] = int64(rng.Intn(3) - 1)
					for j := i + 1; j < d; j++ {
						row[j] = int64(rng.Intn(5) - 2)
					}
				default:
					// Copies, sign changes and resets with large biases.
					row[rng.Intn(d)] = int64(rng.Intn(3) - 1)
					row[d] = int64(rng.Intn(2000001) - 1000000)
				}
				s[k][i] = row
			}
		}
		expect(t, x, s, ticks, literal(x, s, ticks))
	}
}

func TestSimultaneousAndIndependent(t *testing.T) {
	x := []int64{7, -9}
	s := [][][]int64{{{0, 1, 4}, {1, 0, 1}}, {{0, 0, -2}, {1, 1, 0}}}
	saved, ok := Try(x, s, 0)
	if !ok || !slices.Equal(saved, x) {
		t.Fatal("bad initial reply")
	}
	expect(t, x, s, 1, []int64{-5, 8})
	expect(t, x, s, 2, []int64{-2, 3})
	expect(t, x, s, 3, []int64{7, -1})
	if !slices.Equal(saved, []int64{7, -9}) {
		t.Fatal("later calls changed the initial reply")
	}
	saved[0] = 123
	if !slices.Equal(x, []int64{7, -9}) || s[0][0][2] != 4 || s[1][0][2] != -2 {
		t.Fatal("input changed or result aliased input")
	}
}

func TestLongSchedules(t *testing.T) {
	const ticks int64 = 1_000_000_000_000_000
	// One period adds (3,-1) and resets the third slot. One step remains.
	s := [][][]int64{
		{{0, 1, 0, 2}, {1, 0, 0, -3}, {0, 0, 0, 7}},
		{{0, 1, 0, 5}, {1, 0, 0, -1}, {0, 0, 1, 1}},
		{{1, 0, 0, 1}, {0, 1, 0, -2}, {0, 0, 1, 0}},
	}
	q := ticks / 3
	expect(t, []int64{4, 9, 1}, s, ticks, []int64{11 - q, 1 + 3*q, 7})

	// The first slot stays fixed even though powering its coefficient
	// alone would overflow. The other three rotate and gain six per lap.
	rot := [][][]int64{{
		{1000000, 0, 0, 0, -999999},
		{0, 0, 1, 0, 1},
		{0, 0, 0, 1, 2},
		{0, 1, 0, 0, 3},
	}}
	expect(t, []int64{1, 3, 5, 9}, rot, ticks, []int64{1, 6*q + 6, 6*q + 11, 6*q + 6})

	// Seven rotations exceed the short probe. Each full lap adds 28.
	x := []int64{4, -2, 13, 1, 8, -7, 2}
	turn := make([][]int64, 7)
	want := make([]int64, 7)
	for i := range x {
		turn[i] = make([]int64, 8)
		turn[i][(i+1)%7] = 1
		turn[i][7] = int64(i + 1)
		want[i] = x[(i+int(ticks%7))%7] + 28*(ticks/7)
		for j := 0; j < int(ticks%7); j++ {
			want[i] += int64(1 + (i+j)%7)
		}
	}
	expect(t, x, [][][]int64{turn}, ticks, want)

	// The two shears in this order send (x,y) to (x+y,-x).
	// Six pairs restore both fields. ticks/2 leaves two pairs modulo six.
	shears := [][][]int64{
		{{1, 1, 0, 0}, {0, 1, 0, 0}, {0, 0, 1, 1}},
		{{1, 0, 0, 0}, {-1, 1, 0, 0}, {0, 0, 1, 2}},
	}
	expect(t, []int64{2, 5, 0}, shears, ticks, []int64{5, -7, 3 * (ticks / 2)})
	expect(t, []int64{2, 5, 0}, shears, ticks-1, []int64{5, -2, 3*(ticks/2) - 2})

	// x_i = 2 + 2i and y gains 3*x_i - 1 at each step.
	const n int64 = 1_000_000_000
	expect(t, []int64{2, 3}, [][][]int64{{{1, 0, 2}, {3, 1, -1}}}, n, []int64{2 + 2*n, 3 + 2*n + 3*n*n})
	expect(t, []int64{0}, [][][]int64{{{-1, 8}}}, ticks, []int64{0})
	expect(t, []int64{1}, [][][]int64{{{1_000_000, -999999}}}, ticks, []int64{1})
	decline(t, []int64{1}, [][][]int64{{{2, 0}}}, ticks)
	decline(t, []int64{0}, [][][]int64{{{1, 1_000_000}}}, ticks)
}

func TestInactiveGrowingMode(t *testing.T) {
	// The first slot remains one. At time i the last two are -i and
	// 5 + 2i - i^2, even though the full matrix grows exponentially.
	const n int64 = 1_000_000_000
	s := [][][]int64{{
		{1_000_000, 0, 0, -999_999},
		{0, 1, 0, -1},
		{0, 2, 1, 1},
	}}
	expect(t, []int64{1, 0, 5}, s, n, []int64{1, -n, 5 + 2*n - n*n})

	// A longer rotation may also outlast the probe. A bounded literal
	// retry can still resolve this case despite matrix growth.
	step := make([][]int64, 6)
	step[0] = []int64{1_000_000, 0, 0, 0, 0, 0, -999_999}
	for i := 1; i <= 5; i++ {
		step[i] = make([]int64, 7)
		step[i][1+i%5] = 1
	}
	x := []int64{1, 1, 2, 3, 4, 5}
	expect(t, x, [][][]int64{step}, 65, slices.Clone(x))
}

func TestFullWidthRows(t *testing.T) {
	x := make([]int64, 16)
	s := make([][][]int64, 3)
	for k := range s {
		s[k] = make([][]int64, 16)
		for i := range x {
			s[k][i] = make([]int64, 17)
		}
	}
	for i := range x {
		x[i] = 1 << 19
		s[0][i][i] = 1 << 19
		s[1][i][i] = 2
		for j := range s[2][i] {
			s[2][i][j] = 1_000_000
		}
	}
	// At and one above the magnitude bound for the dense row shortcut.
	for _, bias := range []int64{0, 1} {
		s[1][0][16] = bias
		expect(t, x, s, 3, literal(x, s, 3))
	}
}

func TestSignedBoundaries(t *testing.T) {
	const minInt int64 = -1 << 63
	const maxInt int64 = 1<<63 - 1
	expect(t, []int64{-1}, [][][]int64{{{2, 0}}}, 63, []int64{minInt})
	expect(t, []int64{0}, [][][]int64{{{2, 1}}}, 63, []int64{maxInt})
	decline(t, []int64{1}, [][][]int64{{{2, 0}}}, 63)
	decline(t, []int64{-1}, [][][]int64{{{2, 0}}}, 64)
	s := [][][]int64{{{1 << 18, 0}}, {{1 << 18, 0}}, {{1 << 18, 0}}, {{1 << 9, 0}}, {{-1, 0}}}
	expect(t, []int64{-1}, s, 4, []int64{minInt})
	decline(t, []int64{-1}, s, 5)
}

func TestAccumulationLimits(t *testing.T) {
	values := []int64{-1 << 63, -1<<63 + 1, -1 << 32, -1 << 31, -13, -2, -1, 0, 1, 2, 7, 1 << 31, 1 << 32, 1<<63 - 2, 1<<63 - 1}
	for _, a := range values {
		for _, b := range values {
			product := new(big.Int).Mul(big.NewInt(a), big.NewInt(b))
			for _, c := range values {
				want := new(big.Int).Add(product, big.NewInt(c))
				got, ok := accumulate(c, a, b)
				if (ok && (!want.IsInt64() || got != want.Int64())) || (!ok && product.IsInt64() && want.IsInt64()) {
					t.Fatalf("accumulate(%d,%d,%d) got %d ok %v, exact %v", c, a, b, got, ok, want)
				}
			}
		}
	}
}
