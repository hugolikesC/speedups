package parser

import (
	"bytes"
	"encoding/json"
	"slices"
	"strings"
	"testing"
)

func checkAccepted(t *testing.T, data []byte, state []int64, schedule [][][]int64, ticks int64) {
	t.Helper()
	before := bytes.Clone(data)
	s, m, n, ok := Read(data)
	if !bytes.Equal(data, before) {
		t.Fatal("input changed during successful read")
	}
	if !ok || !slices.Equal(s, state) || n != ticks || len(m) != len(schedule) {
		t.Fatalf("wrong result for dimension %d, %d matrices and %d ticks", len(state), len(schedule), ticks)
	}
	for i, matrix := range schedule {
		if len(m[i]) != len(matrix) {
			t.Fatalf("matrix %d has %d rows, expected %d", i, len(m[i]), len(matrix))
		}
		for j, row := range matrix {
			if !slices.Equal(m[i][j], row) {
				t.Fatalf("matrix %d row %d got %v, expected %v", i, j, m[i][j], row)
			}
		}
	}
}

func checkRejected(t *testing.T, data []byte) {
	t.Helper()
	before := bytes.Clone(data)
	s, m, n, ok := Read(data)
	if ok || s != nil || m != nil || n != 0 {
		t.Fatalf("expected complete rejection of %d bytes beginning %.64q", len(data), data)
	}
	if !bytes.Equal(data, before) {
		t.Fatal("input changed during failed read")
	}
}

func exampleData(t *testing.T, d, count, seed int) ([]byte, []int64, [][][]int64, int64) {
	t.Helper()
	entries := [...]int64{-1_000_000, 1_000_000, -1, 0, 1, -42, 731, 90_001, -999_999}
	initial := make([]int64, d)
	for i := range initial {
		initial[i] = entries[(seed+i)%len(entries)]
	}
	mats := make([][][]int64, count)
	for i := range mats {
		mats[i] = make([][]int64, d)
		for j := range mats[i] {
			row := make([]int64, d+1)
			for k := range row {
				row[k] = int64((seed*2017+i*3109+j*509+k*97)%2_000_001) - 1_000_000
			}
			mats[i][j] = row
		}
	}
	ticks := [...]int64{0, 1, 1_000_000_000_000_000, 999_999_999_999_999, int64(seed)}
	n := ticks[seed%len(ticks)]
	raw, err := json.Marshal([3]any{initial, mats, n})
	if err != nil {
		t.Fatal(err)
	}
	return raw, initial, mats, n
}

func TestSyntheticSchedules(t *testing.T) {
	space := strings.NewReplacer("[", "\t[ ", "]", "\n]\r", ",", " ,\t")
	for seed := 0; seed < 600; seed++ {
		raw, s, m, n := exampleData(t, 1+seed%6, 1+(seed/6)%4, seed)
		if seed%5 == 0 {
			raw = []byte(space.Replace(string(raw)))
		}
		checkAccepted(t, raw, s, m, n)
	}
	for _, size := range [][2]int{{1, 16}, {16, 1}, {16, 16}, {15, 15}, {7, 11}} {
		raw, s, m, n := exampleData(t, size[0], size[1], 42)
		checkAccepted(t, raw, s, m, n)
		checkAccepted(t, []byte(space.Replace(string(raw))), s, m, n)
	}
}

func TestKnownDocuments(t *testing.T) {
	checkAccepted(t, []byte("[[3,1],[[[1,0,1],[0,1,-2]]],1000]"),
		[]int64{3, 1}, [][][]int64{{{1, 0, 1}, {0, 1, -2}}}, 1000)
	checkAccepted(t, []byte(" \r\n[[-0,0],[[[-0,1000000,-1000000], [1,-2,0]]],\t-0 ]\n"),
		[]int64{0, 0}, [][][]int64{{{0, 1_000_000, -1_000_000}, {1, -2, 0}}}, 0)
	checkAccepted(t, []byte("[[-1000000],[[[0,-0]],[[1000000,-1000000]]],1000000000000000]"),
		[]int64{-1_000_000}, [][][]int64{{{0, 0}}, {{1_000_000, -1_000_000}}}, 1_000_000_000_000_000)
	// At eight extra bytes the minimal one-matrix input is long enough
	// for two matrices. Both sizing paths must still return one.
	for pad := 0; pad <= 9; pad++ {
		doc := "[[0],[[[0,0]]],0]" + strings.Repeat(" ", pad)
		checkAccepted(t, []byte(doc), []int64{0}, [][][]int64{{{0, 0}}}, 0)
	}
	checkAccepted(t, []byte("[[1],[[[2,3]],[[4,5]]],6]"),
		[]int64{1}, [][][]int64{{{2, 3}}, {{4, 5}}}, 6)
}

func TestBoundsAndPrefixes(t *testing.T) {
	raw, s, m, n := exampleData(t, 16, 16, 82)
	exact := append(raw, bytes.Repeat([]byte{' '}, (128<<10)-len(raw))...)
	checkAccepted(t, exact, s, m, n)
	checkRejected(t, append(exact, '\n'))
	for _, size := range [][2]int{{0, 1}, {17, 1}, {1, 0}, {1, 17}, {16, 17}} {
		doc, _, _, _ := exampleData(t, size[0], size[1], 5)
		checkRejected(t, doc)
	}
	prefix, _, _, _ := exampleData(t, 3, 2, 72)
	for i := 0; i < len(prefix); i++ {
		checkRejected(t, prefix[:i:i])
	}
	checkRejected(t, nil)
}

func TestBadTokens(t *testing.T) {
	bad := []string{
		"", "+0", "+1", "--1", "-", "- 1", "-\t0", "00", "-00", "01", "-01",
		"2 3", "2\n3", "1.", ".3", "-2.0", "1e3", "1E-1", "0x1", "1_0",
		"null", "true", "false", "\"0\"", "[]", "{}", "[0]", "0/*x*/",
		"18446744073709551616", "18446744073709551617",
		"-18446744073709551616", strings.Repeat("9", 110_000),
		"-" + strings.Repeat("0", 110_000), "\x000", "\v0", "\f0", "\u00a00",
	}
	for _, token := range bad {
		checkRejected(t, []byte("[["+token+"],[[[0,0]]],0]"))
		checkRejected(t, []byte("[[0],[[["+token+",0]]],0]"))
		checkRejected(t, []byte("[[0],[[[0,"+token+"]]],0]"))
		checkRejected(t, []byte("[[0],[[[0,0]]],"+token+"]"))
	}
	for _, x := range []string{"1000001", "-1000001", "10000000", "-9100000"} {
		checkRejected(t, []byte("[["+x+"],[[[0,0]]],0]"))
		checkRejected(t, []byte("[[0],[[["+x+",0]]],0]"))
		checkRejected(t, []byte("[[0],[[[0,"+x+"]]],0]"))
	}
	for _, x := range []string{"-1", "-1000000000000000", "1000000000000001", "10000000000000000"} {
		checkRejected(t, []byte("[[0],[[[0,0]]],"+x+"]"))
	}
}

func TestMalformedStructure(t *testing.T) {
	bad := []string{
		" ", "null", "[]", "[[],[],0]", "[[1],null,0]", "[[1],[],0]",
		"[[1],[[]],0]", "[[1],[[[]]],0]", "[[1],[[0,0]],0]",
		"[[1],[[[[0,0]]]],0]", "[[[1]],[[[0,0]]],0]", "[[1],[[[0,0]]],[0]]",
		"[[1],[[[0]]],0]", "[[1],[[[0,0,0]]],0]", "[[1],[[[0,0],[1,2]]],0]",
		"[[1,2],[[[0,0,0]]],0]", "[[1,2],[[[0,0,0],[1,2]]],0]",
		"[[1,2],[[[0,0,0],[1,2,3,4]]],0]", "[[1,2],[[[0,0],[1,2,3,4]]],0]",
		"[[1,],[[[0,0]]],0]", "[[1][[[0,0]]],0]", "[[1],[[[0 0]]],0]",
		"[[1],[[[0,,0]]],0]", "[[1],[[[0,0,]]],0]", "[[1],[[[0,0],]],0]",
		"[[1],[[[0,0]],],0]", "[[1],[[[0,0]][[1,2]]],0]", "[[1],[[[0,0]]]0]",
		"[[1],[[[0,0]]],0,]", "[[1],[[[0,0]]],0,0]", "[[1],[[[0,0]]],0]]",
		"[[1],[[[0,0]]],0]x", "[[1],[[[0,0]]],0]\x00", "[[1],[[[0,0]]],0]\f",
		"\xef\xbb\xbf[[1],[[[0,0]]],0]", "[[1],[[[0,0]]],0]//extra",
		"[[1],[[[0,0]]],0][[1],[[[0,0]]],0]", strings.Repeat("[", 128<<10),
		"[[0],[" + strings.Repeat("[", 120_000),
	}
	for _, text := range bad {
		checkRejected(t, []byte(text))
	}
}

func TestIndependentRows(t *testing.T) {
	for _, shape := range [][2]int{{1, 1}, {2, 1}, {2, 2}, {16, 16}} {
		checkStorage(t, shape[0], shape[1])
	}
}

func checkStorage(t *testing.T, d, count int) {
	t.Helper()
	doc, initial, expected, _ := exampleData(t, d, count, 7)
	before := bytes.Clone(doc)
	state, matrices, _, ok := Read(doc)
	if !ok {
		t.Fatal("valid document rejected")
	}
	if cap(state) != len(state) {
		t.Fatal("state extends into matrix values")
	}
	for _, matrix := range matrices {
		if cap(matrix) != len(matrix) {
			t.Fatal("matrix extends into neighboring rows")
		}
		for _, row := range matrix {
			if cap(row) != len(row) {
				t.Fatal("row extends into neighboring values")
			}
		}
	}
	state[0] = 55
	matrices[0][0][0] = 99
	if state[0] != 55 || matrices[0][0][0] != 99 {
		t.Fatal("state and matrix entries overlap")
	}
	other, again, _, ok := Read(doc)
	if !ok || other[0] != initial[0] || again[0][0][0] != expected[0][0][0] || !bytes.Equal(doc, before) {
		t.Fatal("output mutation affected another read")
	}
}
