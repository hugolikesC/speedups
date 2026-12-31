package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Reconstruct the generator's six simultaneous rows from consecutive poses.
func flightAY(x, y, cruise, a, b int64, phase int) ([]int64, [][][]int64) {
	poses := [8][2]int64{
		{3 * a, 0}, {2 * a, 2 * b}, {0, 3 * b}, {-2 * a, 2 * b},
		{-3 * a, 0}, {-2 * a, -2 * b}, {0, -3 * b}, {2 * a, -2 * b},
	}
	start := poses[phase]
	state := []int64{16 * x, 16 * y, cruise + start[0], start[1], 0, 0}
	schedule := make([][][]int64, 8)
	for i := range schedule {
		from, to := poses[(phase+i)%8], poses[(phase+i+1)%8]
		ax, ay := to[0]-from[0], to[1]-from[1]
		schedule[i] = [][]int64{
			{1, 0, 1, 0, 0, 0, ax}, {0, 1, 0, 1, 0, 0, ay},
			{0, 0, 1, 0, 0, 0, ax}, {0, 0, 0, 1, 0, 0, ay},
			{1, 0, 1, 0, 1, 0, ax}, {0, 1, 0, 1, 0, 1, ay},
		}
	}
	return state, schedule
}

// Only used for at most 24 frames.
func walkAY(state []int64, schedule [][][]int64, ticks int64) []int64 {
	for tick := int64(0); tick < ticks; tick++ {
		next := make([]int64, 6)
		for i, row := range schedule[tick%8] {
			next[i] = row[6]
			for j, value := range state {
				next[i] += row[j] * value
			}
		}
		state = next
	}
	return state
}

// Independently translate each full beat by its measured net displacement.
// This uses all eight rows of impulses and no half-beat symmetry.
func byBeatsAY(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	q, r := ticks/8, ticks%8
	beat := walkAY(state, schedule, 8)
	tail := walkAY(state, schedule, r)
	// Eight endpoints per beat shift by 0, 1, ..., q-1 displacements.
	// The last r endpoints shift by q displacements each.
	shifts := new(big.Int).Mul(big.NewInt(q), big.NewInt(4*(q-1)+r))
	want := make([]*big.Int, 6)
	for axis := range 2 {
		delta := beat[axis] - state[axis]
		want[axis] = big.NewInt(tail[axis] + q*delta)
		want[axis+2] = big.NewInt(tail[axis+2])
		total := new(big.Int).Mul(big.NewInt(q), big.NewInt(beat[axis+4]))
		total.Add(total, big.NewInt(tail[axis+4]))
		want[axis+4] = total.Add(total, new(big.Int).Mul(shifts, big.NewInt(delta)))
	}
	return want
}

func compareAY(t *testing.T, got, want []*big.Int, ticks int64) {
	t.Helper()
	if len(got) != 6 {
		t.Fatalf("got %d fields at tick %d", len(got), ticks)
	}
	for i, v := range got {
		if v == nil || v.Cmp(want[i]) != 0 {
			t.Fatalf("tick %d field %d got %v, want %v", ticks, i, v, want[i])
		}
	}
}

func TestAYPhases(t *testing.T) {
	flights := [][5]int64{
		{32, 48, 16, 1, 3}, {287, 175, -31, -4, 10},
		{111, 76, 31, 3, 8}, {67, 129, -21, -2, 5},
	}
	for _, f := range flights {
		for phase := range 8 {
			state, schedule := flightAY(f[0], f[1], f[2], f[3], f[4], phase)
			initial, original := flightAY(f[0], f[1], f[2], f[3], f[4], phase)
			for ticks := int64(0); ticks <= 24; ticks++ {
				want := make([]*big.Int, 6)
				for i, v := range walkAY(initial, original, ticks) {
					want[i] = big.NewInt(v)
				}
				compareAY(t, Advance(state, schedule, ticks), want, ticks)
			}
			for _, boundary := range []int64{1 << 29, 1_000_000_000_000_000 - 8} {
				for ticks := boundary - 1; ticks <= boundary+8; ticks++ {
					want := byBeatsAY(initial, original, ticks)
					compareAY(t, Advance(state, schedule, ticks), want, ticks)
				}
			}
			if !slices.Equal(state, initial) {
				t.Fatal("state changed")
			}
			for i, step := range original {
				if len(schedule[i]) != len(step) {
					t.Fatal("step shape changed")
				}
				for j, row := range step {
					if !slices.Equal(schedule[i][j], row) {
						t.Fatalf("step %d row %d changed", i, j)
					}
				}
			}
		}
	}
}

func TestAYKnownTrail(t *testing.T) {
	state, schedule := flightAY(32, 48, 16, 1, 3, 0)
	const ticks int64 = 1_000_000_000_000_000
	const q = ticks / 8
	// First beat x endpoints 530, 546, 560, 573, 587, 603, 621, 640.
	// First beat y endpoints 774, 783, 789, 789, 783, 774, 768, 768.
	// Their sums are 4660 and 6228. Each beat adds 128 to each x.
	sx := new(big.Int).Mul(big.NewInt(512*q), big.NewInt(q-1))
	sx.Add(sx, big.NewInt(4660*q))
	want := []*big.Int{
		big.NewInt(512 + 128*q), big.NewInt(768), big.NewInt(19), big.NewInt(0),
		sx, big.NewInt(6228 * q),
	}
	compareAY(t, Advance(state, schedule, ticks), want, ticks)
}
