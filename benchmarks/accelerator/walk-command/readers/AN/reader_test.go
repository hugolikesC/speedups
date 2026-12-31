package parser

import (
	"bytes"
	"encoding/json"
	"slices"
	"strings"
	"testing"
)

func expectWorkflow(t *testing.T, data []byte, next []int, cost []int64, pairs [][2]int64) {
	t.Helper()
	saved := bytes.Clone(data)
	n, c, q, ok := Read(data)
	if !bytes.Equal(data, saved) {
		t.Fatal("modified valid input")
	}
	if !ok || q == nil || !slices.Equal(n, next) || !slices.Equal(c, cost) || !slices.Equal(q, pairs) {
		t.Fatalf("wrong result for %d states and %d requests, input begins %q", len(next), len(pairs), data[:min(100, len(data))])
	}
}

func rejectWorkflow(t *testing.T, data []byte) {
	t.Helper()
	saved := bytes.Clone(data)
	n, c, q, ok := Read(data)
	if !bytes.Equal(data, saved) {
		t.Fatal("modified malformed input")
	}
	if ok || n != nil || c != nil || q != nil {
		t.Fatalf("expected complete rejection, input begins %q", data[:min(100, len(data))])
	}
}

func serialized(t *testing.T, next []int, cost []int64, queries [][2]int64) []byte {
	t.Helper()
	data, err := json.Marshal([3]any{next, cost, queries})
	if err != nil {
		t.Fatal(err)
	}
	return data
}

func TestWorkflowExamples(t *testing.T) {
	expectWorkflow(t, []byte("[[0],[0],[]]"), []int{0}, []int64{0}, [][2]int64{})
	expectWorkflow(t, []byte("[[1,0],[10,-2],[[0,8],[1,0]]]"), []int{1, 0}, []int64{10, -2}, [][2]int64{{0, 8}, {1, 0}})
	expectWorkflow(t, []byte(" \n[\t[ -0 \r], [ -0 ], [ [ -0 , -0 ] ] ]\r\n"), []int{0}, []int64{0}, [][2]int64{{0, 0}})
	expectWorkflow(t, []byte("[[1,-0],[-1000000,1000000],[[1,1000000000000000],[-0,999999999999999],[1,1000000000000000]]]"),
		[]int{1, 0}, []int64{-1000000, 1000000}, [][2]int64{{1, 1_000_000_000_000_000}, {0, 999_999_999_999_999}, {1, 1_000_000_000_000_000}})
}

func TestGeneratedWorkflows(t *testing.T) {
	gaps := [...]string{" ", "\t", "\n\r", "", "  \r\n\t"}
	for k := 0; k < 640; k++ {
		size := 1 + k%23
		next := make([]int, size)
		cost := make([]int64, size)
		queries := make([][2]int64, (k/3)%17)
		for i := range next {
			next[i] = (11*k + i*i + 3*i) % size
			cost[i] = int64((7993*k+303007*i)%2000001) - 1000000
		}
		for i := range queries {
			ticks := int64(k+1)*1_000_000_007 + int64(i)*1_234_567_891_013
			switch (k + i) % 6 {
			case 0:
				ticks = 0
			case 1:
				ticks = 1_000_000_000_000_000
			case 2:
				ticks = int64(i)
			}
			queries[i] = [2]int64{int64((i*7 + k) % size), ticks}
		}
		data := serialized(t, next, cost, queries)
		if k%2 == 1 {
			// Vary only the whitespace on each side of punctuation.
			spaced := make([]byte, 0, 3*len(data))
			for i, b := range data {
				switch b {
				case '[', ']', ',':
					spaced = append(spaced, gaps[(k+i)%len(gaps)]...)
					spaced = append(spaced, b)
					spaced = append(spaced, gaps[(3*k+i)%len(gaps)]...)
				default:
					spaced = append(spaced, b)
				}
			}
			data = spaced
		}
		expectWorkflow(t, data, next, cost, queries)
	}
}

func TestInvalidWorkflowNumbers(t *testing.T) {
	positions := [][2]string{
		{"[[", "],[0],[[0,0]]]"},
		{"[[0],[", "],[[0,0]]]"},
		{"[[0],[0],[[", ",0]]]"},
		{"[[0],[0],[[0,", "]]]"},
	}
	invalid := []string{
		"", "-", "+", "+0", "-+0", "--1", "00", "-00", "01", "-01", "- 0", "-\t0", "0 0",
		"1e1", "0E+2", "0.0", "1.", ".5", "1_0", "0x0", "true", "null", "false", "\"0\"", "[]", "{}",
		"0/* */", "٠", "\xff", "\x000", "0\v", "0\f", "\u00a00", "9999999999999999",
		"10000000000000000", "9223372036854775807", "-9223372036854775808", "18446744073709551616",
		"18446744073709551617", "-18446744073709551616", strings.Repeat("9", 1<<17), "-1" + strings.Repeat("0", 1<<17),
	}
	for _, position := range positions {
		for _, v := range invalid {
			rejectWorkflow(t, []byte(position[0]+v+position[1]))
		}
	}
	for _, s := range []string{
		"[[1],[0],[]]", "[[-1],[0],[]]", "[[0,2],[0,0],[]]",
		"[[0],[1000001],[]]", "[[0],[-1000001],[]]",
		"[[0],[0],[[-1,0]]]", "[[0],[0],[[1,0]]]",
		"[[0],[0],[[0,-1]]]", "[[0],[0],[[0,1000000000000001]]]",
	} {
		rejectWorkflow(t, []byte(s))
	}
}

func TestWorkflowGrammar(t *testing.T) {
	rejectWorkflow(t, nil)
	whole := []byte(" \t[ [1,0], [-12, 7], [[-0,8],[1,1000000000000000]]]")
	for end := 0; end < len(whole); end++ {
		rejectWorkflow(t, whole[:end:end])
	}
	for _, s := range []string{
		"[]", "[[],[],[]]", "[[ ], [  ], [ ] ]", "[[0],[0]]", "[[0],[0],[],[]]",
		"[[0],[0],[]]x", "[[0],[0],[]] []", "[[0],[0],[]]\x00", "[[0],[0],[]]//end",
		"[[0],[0],[]]/* comment */", "\ufeff[[0],[0],[]]", "[[0],[0],[]]\v", "[[0],[0],[]]\u00a0",
		"[[0,],[0],[]]", "[[,0],[0],[]]", "[[0,,0],[0,0],[]]", "[[0] [0],[]]", "[[0],[0] []]",
		"[[0],[],[]]", "[[0,1],[0],[]]", "[[0],[0,1],[]]", "[[0],[0,],[]]", "[[0],[0],[],]",
		"[[0],[0],[0,1]]", "[[0],[0],[[]]]", "[[0],[0],[[0]]]", "[[0],[0],[[0,1,2]]]",
		"[[0],[0],[[0 1]]]", "[[0],[0],[[0,1],]]", "[[0],[0],[[0,1,]]]", "[[0],[0],[[0,1][0,2]]]",
		"[[[0]],[0],[]]", "[[0],[[0]],[]]", "[[0],[0],[[[0,1]]]]", "[[0],[0],null]",
		"[[0],[0],[[0,1]],null]", "[[0],[0],[[0,1],,[0,2]]]", "[[0],[0],[[0,1]],]",
	} {
		rejectWorkflow(t, []byte(s))
	}
}

func TestWorkflowLimits(t *testing.T) {
	const limit = 200_000
	next := make([]int, limit)
	cost := make([]int64, limit)
	queries := make([][2]int64, limit)
	next[0] = limit - 1
	cost[limit-1] = -1_000_000
	queries[limit-1] = [2]int64{limit - 1, 1_000_000_000_000_000}
	expectWorkflow(t, serialized(t, next, cost, queries), next, cost, queries)
	rejectWorkflow(t, serialized(t, next, cost[:limit-1], queries[:0]))
	rejectWorkflow(t, serialized(t, next, append(cost, 0), queries[:0]))
	rejectWorkflow(t, serialized(t, append(next, 0), append(cost, 0), queries[:0]))
	rejectWorkflow(t, serialized(t, []int{0}, []int64{0}, make([][2]int64, limit+1)))
	next[0] = limit
	rejectWorkflow(t, serialized(t, next, cost, queries[:0]))
	next[0] = 0
	queries[limit-1][0] = limit
	rejectWorkflow(t, serialized(t, next, cost, queries))
}

func TestWorkflowByteLimit(t *testing.T) {
	const size = 16 << 20
	padded := bytes.Repeat([]byte{' '}, size+1)
	copy(padded, "[[0],[0],[]]")
	expectWorkflow(t, padded[:size], []int{0}, []int64{0}, [][2]int64{})
	rejectWorkflow(t, padded)
}
