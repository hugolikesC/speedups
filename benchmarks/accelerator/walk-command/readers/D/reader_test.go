package parser

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"slices"
	"strings"
	"testing"
)

func expectWorkflow(t *testing.T, src []byte, next []int, costs []int64, queries [][2]int64) {
	t.Helper()
	before := bytes.Clone(src)
	gotNext, gotCosts, gotQueries, ok := Read(src)
	if !bytes.Equal(src, before) {
		t.Fatal("reader modified input")
	}
	if !ok || gotQueries == nil || !slices.Equal(gotNext, next) || !slices.Equal(gotCosts, costs) || !slices.Equal(gotQueries, queries) {
		t.Fatalf("wrong result for %d states and %d queries, input begins %q", len(next), len(queries), src[:min(len(src), 100)])
	}
}

func rejectWorkflow(t *testing.T, src []byte) {
	t.Helper()
	before := bytes.Clone(src)
	next, costs, queries, ok := Read(src)
	if !bytes.Equal(src, before) {
		t.Fatal("reader modified malformed input")
	}
	if ok || next != nil || costs != nil || queries != nil {
		t.Fatalf("expected rejection with no partial output, %d bytes beginning %q", len(src), src[:min(len(src), 100)])
	}
}

func TestKnownWorkflows(t *testing.T) {
	expectWorkflow(t, []byte("[[0],[0],[]]"), []int{0}, []int64{0}, [][2]int64{})
	expectWorkflow(t, []byte("[[1,0],[10,-2],[[0,8],[1,0]]]"), []int{1, 0}, []int64{10, -2}, [][2]int64{{0, 8}, {1, 0}})
	src := []byte(" \t[\n [ -0, 1,0 ]\r, [ -0 , -1000000 , 1000000 ], \t[ [ -0, -0 ],[2,1000000000000000],\n[1, 9 ],[1,9],[0,8] ] ]\r\n")
	expectWorkflow(t, src, []int{0, 1, 0}, []int64{0, -1000000, 1000000}, [][2]int64{{0, 0}, {2, 1000000000000000}, {1, 9}, {1, 9}, {0, 8}})
	// Minimum possible suffix lengths after each small buffer is full.
	expectWorkflow(t, []byte("[[8,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[]]"),
		[]int{8, 0, 0, 0, 0, 0, 0, 0, 0}, make([]int64, 9), [][2]int64{})
	expectWorkflow(t, []byte("[[0],[0],[[0,0],[0,0],[0,0],[0,0],[0,0]]]"),
		[]int{0}, []int64{0}, make([][2]int64, 5))
}

func TestWorkflowDigitWindow(t *testing.T) {
	// A space or a bracket can be the first byte after the last digit.
	const high int64 = 1_000_000_000_000_000
	expectWorkflow(t, []byte("[[0],[0],[[0,999999999999999],[0,1000000000000000 \t\n],[0,1000000000000000]]]"),
		[]int{0}, []int64{0}, [][2]int64{{0, high - 1}, {0, high}, {0, high}})
	for _, ticks := range []string{"1000000000000001", "9999999999999999", "10000000000000000", "99999999999999999", "1000000000000000 0"} {
		rejectWorkflow(t, []byte("[[0],[0],[[0,"+ticks+"]]]"))
	}
}

func TestWorkflowOwnership(t *testing.T) {
	const input = "[[0],[7],[[0,6]]]"
	src := []byte(input)
	next, costs, qs, ok := Read(src)
	if !ok || len(next) != 1 || len(costs) != 1 || len(qs) != 1 {
		t.Fatal("unexpected shape")
	}
	next[0], costs[0], qs[0][1] = 3, 4, 5
	if string(src) != input {
		t.Fatal("output aliases input")
	}
	expectWorkflow(t, src, []int{0}, []int64{7}, [][2]int64{{0, 6}})
	if next[0] != 3 || costs[0] != 4 || qs[0][1] != 5 {
		t.Fatal("a subsequent read overwrote a retained answer")
	}
}

// The serializer is independent of the reader. Test all 640 size pairs,
// including both sides of the points where storage grows.
func TestGeneratedWorkflows(t *testing.T) {
	rng := rand.New(rand.NewSource(7351))
	for n := 1; n <= 32; n++ {
		for m := 0; m < 20; m++ {
			next := make([]int, n)
			costs := make([]int64, n)
			queries := make([][2]int64, m)
			for i := range next {
				next[i] = rng.Intn(n)
				costs[i] = rng.Int63n(2_000_001) - 1_000_000
			}
			for i := range queries {
				queries[i] = [2]int64{int64(rng.Intn(n)), rng.Int63n(1_000_000_000_000_001)}
			}
			input, err := json.Marshal([3]any{next, costs, queries})
			if err != nil {
				t.Fatal(err)
			}
			switch (n + m) % 3 {
			case 1:
				input = bytes.ReplaceAll(input, []byte(","), []byte(" \n,\t\r"))
			case 2:
				var buf bytes.Buffer
				if err := json.Indent(&buf, input, "", "\t"); err != nil {
					t.Fatal(err)
				}
				input = buf.Bytes()
			}
			expectWorkflow(t, input, next, costs, queries)
		}
	}
}

func TestNumberSyntaxInEveryPosition(t *testing.T) {
	for _, bad := range []string{
		"", "-", "+0", "--0", "- 0", "-\t0", "00", "-00", "01", "-01", "0.0", ".0", "0.",
		"0e0", "-0E1", "0x0", "0_0", "0 0", "０", "NaN", "false", "null", "\"0\"", "[]", "{}",
		"0/**/", "18446744073709551616", "-18446744073709551616", strings.Repeat("9", 65537),
	} {
		for _, pattern := range []string{
			"[[?],[0],[]]", "[[0],[?],[]]", "[[0],[0],[[?,0]]]", "[[0],[0],[[0,?]]]",
		} {
			rejectWorkflow(t, []byte(strings.Replace(pattern, "?", bad, 1)))
		}
	}
}

func TestMalformedStructuresAndRanges(t *testing.T) {
	for _, src := range []string{
		"[[],[],[]]", "[[0],[0]]", "[[0],[0],[],[]]", "[[0],[0],null]",
		"[[0],[0],[0,1]]", "[[0],[0],[[]]]", "[[0],[0],[[0]]]", "[[0],[0],[[0,0,0]]]",
		"[[0],[0],[[[0,0]]]]", "[[0],[],[]]", "[[0,0],[1],[]]", "[[0],[1,2],[]]",
		"[[0,],[0],[]]", "[[0],[0,],[]]", "[[0],[0],[[0,0,]]]", "[[0],[0],[[0,0],]]",
		"[[0],[0],[],]", "[[0] [0],[]]", "[[0],[0],[[0,1][0,2]]]", "[[0],[0],[]]//x",
		"/*x*/[[0],[0],[]]", "[[0],[0],[]][]", "[[-1],[0],[]]", "[[1],[0],[]]",
		"[[0],[1000001],[]]", "[[0],[-1000001],[]]", "[[0],[0],[[1,0]]]", "[[0],[0],[[-1,0]]]",
		"[[0],[0],[[0,-1]]]", "[[0],[0],[[0,1000000000000001]]]",
		"[[9,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[]]",
		"[[0,0,0,0,0,0,0,0,9],[0,0,0,0,0,0,0,0,0],[]]",
		"[[0,0,0,0,0,0,0,0,],[0,0,0,0,0,0,0,0],[]]",
		"[[0,0,0,0,0,0,0,0,0,],[0,0,0,0,0,0,0,0,0,0],[]]",
		"[[0],[0],[[0,0],[0,0],[0,0],[0,0],]]",
		"[[0],[0],[[0,0],[0,0],[0,0],[0,0],[0,0],]]",
		"[[0],[0],[[0,0],[0,0],[0,0],[0,0],[0,0],[0,-1]]]",
		"[[0],[0],[[0,0],[0,0],[0,0],[0,0],[[0,0]]]]",
	} {
		rejectWorkflow(t, []byte(src))
	}
}

func TestWorkflowTruncationAndSeparators(t *testing.T) {
	src := []byte("[[8,2,1,2,0,0,1,3,0],[0,-3,4,-8,0,0,1,2,9],[[0,0],[3,1],[5,55],[7,2],[8,1000000000000000]]]")
	for i, b := range src {
		rejectWorkflow(t, src[:i])
		if b == '[' || b == ']' || b == ',' {
			copySrc := bytes.Clone(src)
			copySrc[i] = ':'
			rejectWorkflow(t, copySrc)
		}
	}
	for b := 0; b < 256; b++ {
		for _, position := range []int{0, 1, len(src)} {
			probe := make([]byte, 0, len(src)+1)
			probe = append(probe, src[:position]...)
			probe = append(probe, byte(b))
			probe = append(probe, src[position:]...)
			switch b {
			case ' ', '\n', '\r', '\t':
				expectWorkflow(t, probe, []int{8, 2, 1, 2, 0, 0, 1, 3, 0}, []int64{0, -3, 4, -8, 0, 0, 1, 2, 9},
					[][2]int64{{0, 0}, {3, 1}, {5, 55}, {7, 2}, {8, 1000000000000000}})
			default:
				rejectWorkflow(t, probe)
			}
		}
	}
}

func TestWorkflowCounts(t *testing.T) {
	const n = 200000
	next := make([]int, n)
	costs := make([]int64, n)
	qs := make([][2]int64, n)
	for i := range next {
		next[i] = n - 1 - i
		costs[i] = 1_000_000
		if i%2 == 0 {
			costs[i] = -1_000_000
		}
		qs[i] = [2]int64{int64(i), 1_000_000_000_000_000 - int64(i)}
	}
	raw, err := json.Marshal([3]any{next, costs, qs})
	if err != nil {
		t.Fatal(err)
	}
	expectWorkflow(t, raw, next, costs, qs)
	tooMany := strings.Repeat("0,", n) + "0"
	rejectWorkflow(t, []byte("[["+tooMany+"],["+tooMany+"],[]]"))
	rejectWorkflow(t, []byte("[[0],[0],["+strings.Repeat("[0,0],", n)+"[0,0]]]"))
}

func TestWorkflowByteLimit(t *testing.T) {
	const size = 16 << 20
	raw := bytes.Repeat([]byte{' '}, size+1)
	copy(raw, "[[0],[0],[]]")
	expectWorkflow(t, raw[:size], []int{0}, []int64{0}, [][2]int64{})
	rejectWorkflow(t, raw)
}
