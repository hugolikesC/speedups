package expert

import (
	"math/big"
	"slices"
	"testing"
)

type fixture struct {
	east, west, port, near, far int64
}

func exchange(site int, km int64) [][]int64 {
	step := make([][]int64, 8)
	for i := range step {
		step[i] = make([]int64, 9)
		step[i][i] = 1
	}
	step[site], step[2] = step[2], step[site]
	step[3][site] = 1
	step[4][2] = 1
	step[5][site] = km
	step[6][2] = km
	step[7][8] = 2 * km
	return step
}

func (f fixture) inputs(roster []int) ([]int64, [][][]int64) {
	state := []int64{f.east, f.west, f.port, f.port, f.east,
		f.port * f.near, f.east * f.near, 2 * f.near}
	routes := [2][][]int64{exchange(0, f.near), exchange(1, f.far)}
	steps := make([][][]int64, len(roster))
	for i, site := range roster {
		steps[i] = routes[site]
	}
	return state, steps
}

// Short simulations read every matrix row, including the opening ledger.
func literal(state []int64, schedule [][][]int64, ticks int) [8]int64 {
	if ticks > 64 {
		panic("only short simulations are permitted")
	}
	var current [8]int64
	copy(current[:], state)
	for tick := 0; tick < ticks; tick++ {
		var next [8]int64
		for i, row := range schedule[tick%len(schedule)] {
			next[i] = row[8]
			for j, v := range current {
				next[i] += row[j] * v
			}
		}
		current = next
	}
	return current
}

func expectLedger(t *testing.T, got []*big.Int, want [8]int64, ticks int64) {
	t.Helper()
	if len(got) != len(want) {
		t.Fatalf("at %d ticks got %d fields", ticks, len(got))
	}
	for i, v := range want {
		if got[i] == nil || got[i].Cmp(big.NewInt(v)) != 0 {
			t.Fatalf("at %d ticks field %d got %v, want %d", ticks, i, got[i], v)
		}
	}
}

func TestShortRosters(t *testing.T) {
	rosters := [][]int{
		{1, 0, 1, 1, 0},
		{1, 1, 0, 0, 1, 0},
		{0, 1, 0, 0, 1, 1, 0},
		{1, 0, 0, 1, 0, 1, 1, 1},
	}
	for _, f := range []fixture{{30, 46, 62, 26, 60}, {36, 52, 73, 39, 102}, {45, 61, 77, 57, 123}} {
		for _, roster := range rosters {
			state, steps := f.inputs(roster)
			original, matrices := f.inputs(roster)
			for ticks := 0; ticks <= 6*len(roster)+2; ticks++ {
				want := literal(original, matrices, ticks)
				got := Advance(state, steps, int64(ticks))
				expectLedger(t, got, want, int64(ticks))
			}
			if !slices.Equal(state, original) {
				t.Fatal("changed the opening ledger")
			}
			for h, step := range steps {
				for i, row := range step {
					if !slices.Equal(row, matrices[h][i]) {
						t.Fatalf("changed step %d row %d", h, i)
					}
				}
			}
		}
	}
}

func TestLongOddRoster(t *testing.T) {
	const ticks int64 = 1_000_000_000_000_000
	f := fixture{36, 52, 73, 39, 102}
	state, steps := f.inputs([]int{1, 0, 1, 1, 0})
	// Each roster swaps just west and port. In two rosters the far
	// route carries each block twice in both directions. The near
	// route carries east twice and each other block once per direction.
	total := f.east + f.west + f.port
	farCars := (ticks / 10) * 2 * total
	nearCars := (ticks / 10) * (total + f.east)
	trips := nearCars + farCars
	km := nearCars*f.near + farCars*f.far
	want := [8]int64{
		f.east, f.west, f.port, f.port + trips, f.east + trips,
		f.port*f.near + km, f.east*f.near + km,
		2*f.near + (ticks/10)*(8*f.near+12*f.far),
	}
	expectLedger(t, Advance(state, steps, ticks), want, ticks)
}

func TestLongEvenRosterWithRemainder(t *testing.T) {
	const ticks int64 = 1_000_000_000_000_000
	f := fixture{45, 61, 77, 57, 123}
	state, steps := f.inputs([]int{1, 1, 0, 0, 1, 0})
	// The first four exchanges undo one another. Each full roster
	// rotates (a,b,c) to (b,c,a). Each route therefore sees every
	// block three times in each direction per eighteen exchanges.
	a, b, c := f.east, f.west, f.port
	total := a + b + c
	perRoute := (ticks / 18) * 3 * total
	// Ten exchanges remain. One roster and two cancelling pairs give
	// the following route totals, with five train pairs on each route.
	nearLoaded := perRoute + total + 2*a
	farLoaded := perRoute + 2*total - a
	nearEmpty := perRoute + 2*total - c
	farEmpty := perRoute + total + 2*c
	want := [8]int64{
		b, c, a, c + nearLoaded + farLoaded, a + nearEmpty + farEmpty,
		c*f.near + nearLoaded*f.near + farLoaded*f.far,
		a*f.near + nearEmpty*f.near + farEmpty*f.far,
		2*f.near + ticks*(f.near+f.far),
	}
	expectLedger(t, Advance(state, steps, ticks), want, ticks)
}
