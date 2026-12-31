package parser

import (
	"bytes"
	"encoding/json"
	"slices"
	"strings"
	"testing"
)

func verifyJob(t *testing.T, input []byte, state []int64, schedule [][][]int64, ticks int64) {
	t.Helper()
	saved := bytes.Clone(input)
	got, matrices, count, ok := Read(input)
	if !bytes.Equal(saved, input) {
		t.Fatal("input changed on success")
	}
	if !ok || count != ticks || !slices.Equal(got, state) || len(matrices) != len(schedule) {
		t.Fatalf("incorrect header for %d bytes, dimension %d, schedule length %d", len(input), len(state), len(schedule))
	}
	for i, matrix := range schedule {
		if len(matrices[i]) != len(matrix) {
			t.Fatalf("wrong row count in matrix %d", i)
		}
		for j, row := range matrix {
			if !slices.Equal(matrices[i][j], row) {
				t.Fatalf("wrong values in matrix %d row %d", i, j)
			}
		}
	}
}

func rejectJob(t *testing.T, input []byte) {
	t.Helper()
	saved := bytes.Clone(input)
	state, schedule, ticks, ok := Read(input)
	if !bytes.Equal(saved, input) {
		t.Fatal("input changed on failure")
	}
	if ok || state != nil || schedule != nil || ticks != 0 {
		t.Fatalf("incorrect failure result for %d bytes beginning %q", len(input), input[:min(60, len(input))])
	}
}

func encodeJob(t *testing.T, state []int64, schedule [][][]int64, ticks int64, style int) []byte {
	t.Helper()
	job := []any{state, schedule, ticks}
	var data []byte
	var err error
	if style == 1 {
		data, err = json.MarshalIndent(job, "", "\t")
	} else {
		data, err = json.Marshal(job)
	}
	if err != nil {
		t.Fatal(err)
	}
	if style == 2 {
		// In compact integer arrays, zero after a separator is a whole token.
		data = bytes.ReplaceAll(data, []byte("[0"), []byte("[-0"))
		data = bytes.ReplaceAll(data, []byte(",0"), []byte(",-0"))
	}
	return data
}

func numericalJob(d, count, seed int) ([]int64, [][][]int64) {
	s := uint64(seed) + 11
	draw := func() int64 {
		s = s*6364136223846793005 + 1442695040888963407
		switch (s >> 48) & 7 {
		case 0:
			return -1_000_000
		case 1:
			return 1_000_000
		case 2:
			return 0
		case 3:
			return int64(s%19) - 9
		default:
			return int64((s>>20)%2_000_001) - 1_000_000
		}
	}
	state := make([]int64, d)
	for i := range state {
		state[i] = draw()
	}
	schedule := make([][][]int64, count)
	for k := range schedule {
		matrix := make([][]int64, d)
		for i := range matrix {
			row := make([]int64, d+1)
			for j := range row {
				row[j] = draw()
			}
			matrix[i] = row
		}
		schedule[k] = matrix
	}
	return state, schedule
}

func TestKnownJobs(t *testing.T) {
	verifyJob(t, []byte("[[0],[[[0,0]]],0]"),
		[]int64{0}, [][][]int64{{{0, 0}}}, 0)
	verifyJob(t, []byte("[[3,1],[[[1,0,1],[0,1,-2]]],1000]"),
		[]int64{3, 1}, [][][]int64{{{1, 0, 1}, {0, 1, -2}}}, 1000)
	verifyJob(t, []byte(" \r\n[\t[ -0 ] , [ [ [ -1000000 , 1000000 ] ] ,\r [[-0,0]] ] , -0 \n]\t"),
		[]int64{0}, [][][]int64{{{-1_000_000, 1_000_000}}, {{0, 0}}}, 0)
	verifyJob(t, []byte("[[-1000000,1000000],[[[0,-1,2],[-3,4,-5]]],1000000000000000]"),
		[]int64{-1_000_000, 1_000_000}, [][][]int64{{{0, -1, 2}, {-3, 4, -5}}}, 1_000_000_000_000_000)
}

func TestGeneratedJobs(t *testing.T) {
	for i := 0; i < 630; i++ {
		state, schedule := numericalJob(1+i%6, 1+(i/6)%5, i)
		ticks := int64(i) * 1_234_567_891
		switch i % 7 {
		case 0:
			ticks = 0
		case 1:
			ticks = 1_000_000_000_000_000
		}
		verifyJob(t, encodeJob(t, state, schedule, ticks, (i/30)%3), state, schedule, ticks)
	}
}

func TestLargestScheduleAndInputLimit(t *testing.T) {
	state, schedule := numericalJob(16, 16, 881)
	const ticks = 999_999_999_999_999
	doc := encodeJob(t, state, schedule, ticks, 0)
	verifyJob(t, doc, state, schedule, ticks)
	const limit = 128 << 10
	padding := bytes.Repeat([]byte(" "), limit-len(doc))
	padded := append(padding, doc...)
	verifyJob(t, padded, state, schedule, ticks)
	rejectJob(t, append(padded, '\n'))
	// The shortest possible spelling of the maximum number of rows.
	clear(state)
	for _, matrix := range schedule {
		for _, row := range matrix {
			clear(row)
		}
	}
	verifyJob(t, encodeJob(t, state, schedule, 0, 0), state, schedule, 0)
}

func TestBadDimensions(t *testing.T) {
	for _, sizes := range [][2]int{{0, 1}, {1, 0}, {17, 1}, {1, 17}, {16, 17}} {
		state, schedule := numericalJob(sizes[0], sizes[1], 7)
		rejectJob(t, encodeJob(t, state, schedule, 3, 0))
	}
	state, schedule := numericalJob(2, 2, 4)
	// Preserve the total bracket count but move one row between matrices.
	schedule[1] = append(schedule[1], schedule[0][1])
	schedule[0] = schedule[0][:1]
	rejectJob(t, encodeJob(t, state, schedule, 3, 0))
	for _, width := range []int{0, 1, 2, 4, 17, 18} {
		state, schedule = numericalJob(2, 2, width)
		schedule[1][1] = make([]int64, width)
		rejectJob(t, encodeJob(t, state, schedule, 3, 1))
	}
	state, schedule = numericalJob(16, 1, 25)
	schedule[0][15] = append(schedule[0][15], 0)
	rejectJob(t, encodeJob(t, state, schedule, 0, 0))
}

func TestBadNumbers(t *testing.T) {
	for _, token := range []string{
		"", "-", "+", "+0", "+23", "00", "-00", "04", "-04", "--2", "-+1",
		"1 2", "- 1", "-\n3", "0.0", ".2", "2.", "0e1", "-3E+1", "0xf", "1_2",
		"true", "false", "null", "NaN", "Infinity", "\"5\"", "[5]", "{}", "1/*x*/",
		"9223372036854775808", "18446744073709551616", "-18446744073709551616",
		strings.Repeat("0", 20000), strings.Repeat("9", 120000), "-" + strings.Repeat("8", 50000),
	} {
		rejectJob(t, []byte("[["+token+"],[[[1,2]]],4]"))
		rejectJob(t, []byte("[[1],[[[2,"+token+"]]],4]"))
		rejectJob(t, []byte("[[1],[[[2,3]]],"+token+"]"))
	}
	for _, token := range []string{"1000001", "-1000001", "10000000", "-999999999999999"} {
		rejectJob(t, []byte("[["+token+"],[[[2,3]]],4]"))
		rejectJob(t, []byte("[[1],[[["+token+",3]]],4]"))
	}
	for _, token := range []string{"-1", "-1000000000000000", "1000000000000001", "9999999999999999"} {
		rejectJob(t, []byte("[[1],[[[2,3]]],"+token+"]"))
	}
}

func TestSyntaxAndTruncation(t *testing.T) {
	rejectJob(t, nil)
	for _, text := range []string{
		"", " ", "[]", "null", "[null,[],0]", "[[],[],0]", "[1,[[[1,0]]],0]",
		"[[1],[[1,0]],0]", "[[1],[[[[1,0]]]],0]", "[[1],[[[1,0]]],0,1]",
		"[[1,],[[[1,0]]],0]", "[[1],[[[1,0,]]],0]", "[[1],[[[1,0],]],0]",
		"[[1],[[[1,0]],],0]", "[[1],[[[1,0]]],0,]", "[[1],[[[1,0]]],0]/*ok*/",
		"[[1],[[[1,0]]],0] []", "[[1],[[[1,0]]],0]\x00", "[[1],[[[1,0]]],0]\v",
		"[[1],[[[1,0]]],0]\f", "[[1],[[[1,0]]],0]\u00a0", "\ufeff[[1],[[[1,0]]],0]",
		strings.Repeat("[", 128<<10), "[[1],[" + strings.Repeat("[", 40000),
	} {
		rejectJob(t, []byte(text))
	}
	doc := []byte("[[-21,5],[[[3,4,6],[2,-7,1]],[[1,0,3],[0,1,2]]],8542]")
	for i, c := range doc {
		rejectJob(t, doc[:i])
		if c == '[' || c == ']' || c == ',' {
			for _, wrong := range []byte{'[', ']', ',', ' ', ':', '\v'} {
				if c != wrong {
					broken := bytes.Clone(doc)
					broken[i] = wrong
					rejectJob(t, broken)
				}
			}
		}
	}
}

func TestIndependentStorage(t *testing.T) {
	doc := []byte("[[2],[[[3,4]],[[5,6]]],7]")
	s, m, _, ok := Read(doc)
	s2, m2, _, ok2 := Read(doc)
	if !ok || !ok2 {
		t.Fatal("invalid result on repeated reads")
	}
	s[0] = -25
	m[0][0][0] = 91
	s = append(s, 101)
	m[0][0] = append(m[0][0], 102)
	m[0] = append(m[0], []int64{103, 104})
	if m[0][0][0] != 91 || m[1][0][0] != 5 || s2[0] != 2 || m2[0][0][0] != 3 {
		t.Fatal("results share writable storage")
	}
	clear(doc)
	if s2[0] != 2 || m2[1][0][1] != 6 {
		t.Fatal("result changed with input")
	}
}

func TestInterTokenWhitespace(t *testing.T) {
	// Exercise every possible byte immediately before a signed field.
	for n := 0; n < 256; n++ {
		doc := append([]byte("[[5],[[[1,"), byte(n))
		doc = append(doc, "-2]]],0]"...)
		switch byte(n) {
		case ' ', '\n', '\r', '\t':
			verifyJob(t, doc, []int64{5}, [][][]int64{{{1, -2}}}, 0)
		default:
			rejectJob(t, doc)
		}
	}
}

func TestSmallJobStorage(t *testing.T) {
	doc := []byte("[[1,-2],[[[10,11,12],[20,21,22]]],8]")
	s, m, _, ok := Read(doc)
	if !ok || len(s) != 2 || len(m) != 1 || len(m[0]) != 2 {
		t.Fatal("unexpected small job shape")
	}
	if cap(s) != len(s) || cap(m[0]) != len(m[0]) {
		t.Fatal("small job exposes excess storage")
	}
	s = append(s, -1)
	m[0][0] = append(m[0][0], -2)
	if s[2] != -1 || m[0][0][0] != 10 || m[0][1][0] != 20 {
		t.Fatal("appending to a short result changed another row")
	}
	verifyJob(t, doc, []int64{1, -2}, [][][]int64{{{10, 11, 12}, {20, 21, 22}}}, 8)
}
