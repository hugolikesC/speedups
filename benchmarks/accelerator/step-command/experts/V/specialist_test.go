package expert

import (
	"math/big"
	"slices"
	"testing"
)

type printJob struct {
	boxes, perBox, itemDots, boxDots int64
}

func threeJobs() []printJob {
	return []printJob{
		{30, 24, 19000, 38000},
		{10, 12, 10000, 30000},
		{20, 16, 15000, 25000},
	}
}

func printerInput(jobs []printJob, pitch, backfeed, proof, doneBoxes, perBox int64) ([]int64, [][][]int64) {
	first := jobs[0]
	doneItems := doneBoxes * perBox
	ribbon := (doneItems + doneBoxes + 1) * pitch
	state := []int64{
		doneItems + first.boxes*first.perBox, doneBoxes + first.boxes,
		doneItems, doneBoxes, ribbon, ribbon + 2*backfeed,
		doneItems*first.itemDots + doneBoxes*first.boxDots + proof,
	}
	schedule := make([][][]int64, len(jobs))
	for i, job := range jobs {
		next := jobs[(i+1)%len(jobs)]
		u, c := job.itemDots, job.boxDots
		schedule[i] = [][]int64{
			{1, 0, 0, 0, 0, 0, 0, next.boxes * next.perBox},
			{0, 1, 0, 0, 0, 0, 0, next.boxes},
			{1, 0, 0, 0, 0, 0, 0, 0},
			{0, 1, 0, 0, 0, 0, 0, 0},
			{pitch, pitch, -pitch, -pitch, 1, 0, 0, pitch},
			{pitch, pitch, -pitch, -pitch, 0, 1, 0, pitch + 2*backfeed},
			{u, c, -u, -c, 0, 0, 1, proof},
		}
	}
	return state, schedule
}

func requirePrinter(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []*big.Int) {
	t.Helper()
	original := slices.Clone(state)
	rows := make([][]int64, 0, 7*len(schedule))
	for _, step := range schedule {
		for _, row := range step {
			rows = append(rows, slices.Clone(row))
		}
	}
	got := Advance(state, schedule, ticks)
	if !slices.Equal(original, state) || len(got) != 7 {
		t.Fatalf("input changed or invalid output length at %d ticks", ticks)
	}
	for i, step := range schedule {
		if len(step) != 7 {
			t.Fatalf("step %d changed shape", i)
		}
		for j, row := range step {
			if !slices.Equal(row, rows[7*i+j]) {
				t.Fatalf("step %d row %d changed", i, j)
			}
		}
	}
	for i, value := range want {
		if got[i] == nil || got[i].Cmp(value) != 0 {
			t.Fatalf("at %d ticks, field %d got %v, want %v", ticks, i, got[i], value)
		}
	}
}

// Evaluate the original rows simultaneously for at most 26 small batches.
func shortRun(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	for i := int64(0); i < ticks; i++ {
		next := make([]int64, 7)
		for j, row := range schedule[i%int64(len(schedule))] {
			next[j] = row[7]
			for k, v := range state {
				next[j] += row[k] * v
			}
		}
		state = next
	}
	answer := make([]*big.Int, 7)
	for i, v := range state {
		answer[i] = big.NewInt(v)
	}
	return answer
}

func TestPrinterShortRuns(t *testing.T) {
	eight := []printJob{
		{6, 4, 6500, 18000}, {23, 12, 8013, 19119}, {14, 8, 14531, 34070},
		{15, 16, 7123, 30007}, {19, 6, 12345, 29654}, {27, 24, 9654, 26890},
		{8, 4, 9103, 21234}, {12, 12, 18999, 37999},
	}
	for _, jobs := range [][]printJob{threeJobs(), eight} {
		state, schedule := printerInput(jobs, 38, 3, 4000, 1, 4)
		for ticks := int64(0); ticks <= int64(3*len(jobs)+2); ticks++ {
			requirePrinter(t, state, schedule, ticks, shortRun(state, schedule, ticks))
		}
	}
}

func repeatedCharge(start, charge, repetitions int64) *big.Int {
	change := new(big.Int).Mul(big.NewInt(charge), big.NewInt(repetitions))
	return change.Add(change, big.NewInt(start))
}

func TestPrinterLongPartialPeriod(t *testing.T) {
	state, schedule := printerInput(threeJobs(), 76, 12, 12000, 2, 7)
	const ticks int64 = 1_000_000_000_000_000
	const periods = ticks / 3
	// One three-job manifest prints 1160 items, 60 cartons and three
	// proofs. A final first job leaves the second job in the scanner.
	items := 14 + 1160*periods + 720
	boxes := 2 + 60*periods + 30
	requirePrinter(t, state, schedule, ticks, []*big.Int{
		big.NewInt(items + 120), big.NewInt(boxes + 10),
		big.NewInt(items), big.NewInt(boxes),
		repeatedCharge(1292+57076, 92948, periods),
		repeatedCharge(1316+57100, 93020, periods),
		repeatedCharge(354000+14832000, 14832000+1512000+5312000, periods),
	})
}

func TestPrinterMeterBoundary(t *testing.T) {
	job := printJob{30, 24, 19000, 38000}
	state, schedule := printerInput([]printJob{job, job, job}, 76, 12, 12000, 2, 7)
	// The firing counter is the first to cross the signed 64-bit limit.
	const lastFit int64 = ((1 << 63) - 1 - 354000) / 14832000
	for _, ticks := range []int64{lastFit - 1, lastFit, lastFit + 1, 1_000_000_000_000_000} {
		requirePrinter(t, state, schedule, ticks, []*big.Int{
			repeatedCharge(734, 720, ticks), repeatedCharge(32, 30, ticks),
			repeatedCharge(14, 720, ticks), repeatedCharge(2, 30, ticks),
			repeatedCharge(1292, 57076, ticks), repeatedCharge(1316, 57100, ticks),
			repeatedCharge(354000, 14832000, ticks),
		})
	}
}
