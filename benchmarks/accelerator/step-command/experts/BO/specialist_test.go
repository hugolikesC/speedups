package expert

import (
	"math/big"
	"slices"
	"testing"
)

type fixture struct {
	upper, lower, left, top int64
}

// The two clearances locate the shoulder. The last two rows of each
// command accumulate the new tip, using the old state in every row.
func (f fixture) arm(dx, dy int64) ([]int64, [][][]int64) {
	reach := f.upper + f.lower
	ax, ay := reach+f.left, -f.upper-f.top
	state := []int64{ax + f.upper*dx, ay + f.upper*dy, ax + reach*dx, ay + reach*dy, 0, 0}
	s, d := ax+ay, ay-ax
	swing := [][]int64{
		{0, -1, 0, 0, 0, 0, s}, {1, 0, 0, 0, 0, 0, d},
		{0, 0, 0, -1, 0, 0, s}, {0, 0, 1, 0, 0, 0, d},
		{0, 0, 0, -1, 1, 0, s}, {0, 0, 1, 0, 0, 1, d},
	}
	bend := [][]int64{
		{1, 0, 0, 0, 0, 0, 0}, {0, 1, 0, 0, 0, 0, 0},
		{1, -1, 0, 1, 0, 0, 0}, {1, 1, -1, 0, 0, 0, 0},
		{1, -1, 0, 1, 1, 0, 0}, {1, 1, -1, 0, 0, 1, 0},
	}
	extend := [][]int64{
		{1, 0, 0, 0, 0, 0, 0}, {0, 1, 0, 0, 0, 0, 0},
		{1, 1, 0, -1, 0, 0, 0}, {-1, 1, 1, 0, 0, 0, 0},
		{1, 1, 0, -1, 1, 0, 0}, {-1, 1, 1, 0, 0, 1, 0},
	}
	return state, [][][]int64{swing, bend, swing, extend}
}

func literalStep(old []int64, step [][]int64) []int64 {
	next := make([]int64, len(old))
	for i, row := range step {
		next[i] = row[len(old)]
		for j, v := range old {
			next[i] += row[j] * v
		}
	}
	return next
}

func requireArm(t *testing.T, ticks int64, got []*big.Int, want []int64) {
	t.Helper()
	if len(got) != len(want) {
		t.Fatalf("tick %d returned %d fields, wanted %d", ticks, len(got), len(want))
	}
	for i, x := range want {
		if got[i] == nil || !got[i].IsInt64() || got[i].Int64() != x {
			t.Fatalf("tick %d field %d returned %v, wanted %d", ticks, i, got[i], x)
		}
	}
}

func TestArmLiteral(t *testing.T) {
	mounts := []fixture{
		{200, 100, 0, 0}, {327, 227, 255, 255}, {327, 100, 0, 255},
		{200, 227, 255, 0}, {241, 159, 37, 109}, {301, 122, 61, 200},
	}
	for _, mount := range mounts {
		for _, direction := range [][2]int64{{1, 0}, {0, 1}, {-1, 0}, {0, -1}} {
			dx, dy := direction[0], direction[1]
			state, commands := mount.arm(dx, dy)
			saved, original := mount.arm(dx, dy)
			want := saved
			for tick := int64(0); tick <= 80; tick++ {
				requireArm(t, tick, Advance(state, commands, tick), want)
				want = literalStep(want, original[tick%4])
			}
			if !slices.Equal(saved, state) {
				t.Fatal("advance changed the initial state")
			}
			for k, rows := range original {
				for i, row := range rows {
					if !slices.Equal(row, commands[k][i]) {
						t.Fatalf("advance changed step %d row %d", k, i)
					}
				}
			}
		}
	}
}

func TestLongDwell(t *testing.T) {
	// Hand-traced elbow and tip stops about (300, -200), initially east.
	stops := [8][4]int64{
		{300, 0, 300, 100}, {300, 0, 400, 0},
		{100, -200, 100, -100}, {100, -200, 0, -200},
		{300, -400, 300, -500}, {300, -400, 200, -400},
		{500, -200, 500, -300}, {500, -200, 600, -200},
	}
	state, commands := (fixture{200, 100, 0, 0}).arm(1, 0)
	const begin int64 = 1000000000000000 - 8
	var sx, sy int64
	for _, stop := range stops {
		sx += stop[2]
		sy += stop[3]
	}
	sx *= begin / 8
	sy *= begin / 8
	for i := 0; i <= 8; i++ {
		tick := begin + int64(i)
		p := stops[(i+7)%8]
		want := []int64{p[0], p[1], p[2], p[3], sx, sy}
		requireArm(t, tick, Advance(state, commands, tick), want)
		if i < 8 {
			sx += stops[i][2]
			sy += stops[i][3]
		}
	}
}

func TestArmResultsIndependent(t *testing.T) {
	f := fixture{327, 227, 255, 255}
	state, commands := f.arm(1, 0)
	got := Advance(state, commands, 0)
	requireArm(t, 0, got, state)
	got[0].SetInt64(-123)
	got[4].SetInt64(888)
	requireArm(t, 0, got, []int64{-123, state[1], state[2], state[3], 888, 0})
	requireArm(t, 0, Advance(state, commands, 0), state)
	if got[0].Int64() != -123 || got[4].Int64() != 888 {
		t.Fatal("later answer changed an earlier one")
	}
}
