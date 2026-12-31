package expert

import (
	"math/big"
	"slices"
	"testing"
)

type shotG struct {
	x, y, belt     int64
	ux, uy, vx, vy int64
	h, k           int64
}

func (s shotG) inputs() ([]int64, [][][]int64) {
	ramp := func(half, dx, dy int64) [][]int64 {
		return [][]int64{
			{1, 0, 2 * half, 0, half * dx},
			{0, 1, 0, 2 * half, half * dy},
			{0, 0, 1, 0, dx},
			{0, 0, 0, 1, dy},
		}
	}
	return []int64{s.x, s.y, s.belt + s.ux, s.uy}, [][][]int64{
		ramp(s.h, s.vx-s.ux, s.vy-s.uy),
		ramp(s.k, -s.ux-s.vx, -s.uy-s.vy),
		ramp(s.h, s.ux-s.vx, s.uy-s.vy),
		ramp(s.k, s.ux+s.vx, s.uy+s.vy),
	}
}

// A bounded reference evaluates whole rows against the untouched prior state.
func literalG(state []int64, steps [][][]int64, ticks int64) [4]int64 {
	current := [4]int64(state)
	for i := int64(0); i < ticks; i++ {
		var next [4]int64
		for j, row := range steps[i%4] {
			next[j] = row[4]
			for k, v := range current {
				next[j] += row[k] * v
			}
		}
		current = next
	}
	return current
}

func checkG(t *testing.T, shot shotG, ticks int64, x *big.Int, y, vx, vy int64) {
	t.Helper()
	state, schedule := shot.inputs()
	got := Advance(state, schedule, ticks)
	want := []*big.Int{x, big.NewInt(y), big.NewInt(vx), big.NewInt(vy)}
	if len(got) != len(want) {
		t.Fatalf("ticks=%d got %d fields", ticks, len(got))
	}
	for i, v := range got {
		if v == nil || v.Cmp(want[i]) != 0 {
			t.Fatalf("shot=%+v ticks=%d field=%d got %v want %v", shot, ticks, i, v, want[i])
		}
	}
	original, cues := shot.inputs()
	if !slices.Equal(state, original) {
		t.Fatal("initial state changed")
	}
	for i, step := range cues {
		if len(schedule[i]) != len(step) {
			t.Fatal("cue length changed")
		}
		for j, row := range step {
			if !slices.Equal(schedule[i][j], row) {
				t.Fatalf("cue %d row %d changed", i, j)
			}
		}
	}
}

func TestLiteralCuesG(t *testing.T) {
	shots := []shotG{
		{-400000, 400000, 300, 3000, -1200, 1200, -7000, 10, 30},
		{400000, -400000, 1500, 7000, 1200, -1200, 7000, 30, 10},
		{-17, 25, 937, 5123, 0, 0, -3412, 19, 27},
		{0, 0, 1500, 7000, -1200, -1200, 7000, 30, 30},
	}
	for _, shot := range shots {
		state, schedule := shot.inputs()
		for ticks := int64(0); ticks <= 67; ticks++ {
			want := literalG(state, schedule, ticks)
			checkG(t, shot, ticks, big.NewInt(want[0]), want[1], want[2], want[3])
		}
	}
}

func TestLastFourCuesG(t *testing.T) {
	const horizon int64 = 1000000000000000
	shot := shotG{0, 0, 1500, 7000, -1200, -1200, 7000, 30, 30}
	// At the last boundary, the product has travelled 60 frames per cue.
	// Working backwards, each ramp covers 30 times its two endpoint
	// velocities added together. These marks are in floor coordinates.
	end := new(big.Int).Mul(big.NewInt(60*horizon), big.NewInt(1500))
	for _, p := range []struct{ back, offset, y, vx, vy int64 }{
		{0, 0, 0, 8500, -1200},
		{1, -336000, 246000, 2700, -7000},
		{2, -252000, 420000, -5500, 1200},
		{3, -96000, 174000, 300, 7000},
	} {
		wantX := new(big.Int).Add(end, big.NewInt(p.offset))
		checkG(t, shot, horizon-p.back, wantX, p.y, p.vx, p.vy)
	}
}

func TestSignedLimitG(t *testing.T) {
	shot := shotG{0, -9, 1500, 3000, 7, 1200, -3000, 30, 30}
	// With 240 frames per lap the conveyor moves 360000 units each lap.
	const lastWhole int64 = (1<<63 - 1) / 360000
	for laps := lastWhole - 8; laps <= lastWhole+1; laps++ {
		wantX := new(big.Int).Mul(big.NewInt(laps), big.NewInt(360000))
		checkG(t, shot, 4*laps, wantX, -9, 4500, 7)
	}
}

func TestUnequalLongCuesG(t *testing.T) {
	shot := shotG{-400000, 400000, 300, 3000, -1200, 1200, -7000, 10, 11}
	// A lap lasts 84 frames. At the horizon the belt has covered
	// 6.3e18 micrometres. The last ramp covers (26400, 63800).
	const endX int64 = 6_300_000_000_000_000_000 - 400000
	checkG(t, shot, 999999999999999, big.NewInt(endX-26400), 400000-63800, -900, 7000)
}
