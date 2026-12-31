package parser

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"slices"
	"strconv"
	"strings"
	"testing"
)

func requireWorkflow(t *testing.T, data []byte, next []int, costs []int64, requests [][2]int64) {
	t.Helper()
	before := bytes.Clone(data)
	a, b, c, ok := Read(data)
	if !bytes.Equal(before, data) {
		t.Fatal("input was modified")
	}
	if !ok || c == nil || !slices.Equal(a, next) || !slices.Equal(b, costs) || !slices.Equal(c, requests) {
		t.Fatalf("wrong result for %d bytes beginning %q, success %t, lengths %d %d %d", len(data), data[:min(len(data), 100)], ok, len(a), len(b), len(c))
	}
}

func requireBadWorkflow(t *testing.T, data []byte) {
	t.Helper()
	before := bytes.Clone(data)
	a, b, c, ok := Read(data)
	if !bytes.Equal(before, data) {
		t.Fatal("invalid input was modified")
	}
	if ok || a != nil || b != nil || c != nil {
		t.Fatalf("expected failure with nil outputs for %d bytes beginning %q", len(data), data[:min(len(data), 100)])
	}
}

func TestWorkflowExamples(t *testing.T) {
	requireWorkflow(t, []byte("[[0],[0],[]]"), []int{0}, []int64{0}, [][2]int64{})
	requireWorkflow(t, []byte("[[-0],[-0],[[-0,-0]]]"), []int{0}, []int64{0}, [][2]int64{{0, 0}})
	requireWorkflow(t, []byte(" \t[\r[1, -0 ] ,\n [ -1000000,\t1000000], [ [-0, 1000000000000000 ] , [1,-0] ] ] \n"),
		[]int{1, 0}, []int64{-1000000, 1000000}, [][2]int64{{0, 1000000000000000}, {1, 0}})
}

func TestWorkflowGenerated(t *testing.T) {
	rng := rand.New(rand.NewSource(4813))
	for i := 0; i < 720; i++ {
		n := 1 + rng.Intn(17)
		next, costs := make([]int, n), make([]int64, n)
		for j := range next {
			next[j] = rng.Intn(n)
			costs[j] = int64(rng.Intn(2000001) - 1000000)
		}
		requests := make([][2]int64, i%21)
		for j := range requests {
			ticks := rng.Int63n(1000000000000001)
			switch (i + j) % 5 {
			case 0:
				ticks = 0
			case 1:
				ticks = rng.Int63n(10000)
			case 2:
				ticks = rng.Int63n(1000000000)
			}
			requests[j] = [2]int64{int64(rng.Intn(n)), ticks}
		}
		data, err := json.Marshal([3]any{next, costs, requests})
		if err != nil {
			t.Fatal(err)
		}
		if i%3 == 1 {
			data = bytes.ReplaceAll(data, []byte(","), []byte("\t,\r\n "))
		}
		requireWorkflow(t, data, next, costs, requests)
	}
}

func TestWorkflowDigitBoundaries(t *testing.T) {
	const prefix = "[[0],[0],[[0,"
	for _, digits := range []string{"987654321012345", "1000000000000000", "999999999999999"} {
		for width := 1; width <= len(digits); width++ {
			token := digits[:width]
			want, err := strconv.ParseInt(token, 10, 64)
			if err != nil {
				t.Fatal(err)
			}
			for _, ending := range []string{"]]]", " \t\r\n]]]                ", "]]]                "} {
				requireWorkflow(t, []byte(prefix+token+ending), []int{0}, []int64{0}, [][2]int64{{0, want}})
			}
		}
	}
	// Insert each non-digit between digits. The final lane needs a
	// seventeenth byte so even legal JSON whitespace breaks the token.
	for pos := 1; pos <= 15; pos++ {
		data := []byte(prefix + "1" + strings.Repeat("0", max(15, pos+1)) + "]]]")
		for v := 0; v < 256; v++ {
			if '0' <= v && v <= '9' {
				continue
			}
			data[len(prefix)+pos] = byte(v)
			requireBadWorkflow(t, data)
		}
	}
}

func TestWorkflowMalformed(t *testing.T) {
	full := []byte("[[1,0],[10,-2],[[0,8],[1,1000000000000000]]]")
	for i := 0; i < len(full); i++ {
		requireBadWorkflow(t, full[:i:i])
	}
	for _, data := range []string{
		"[]", "[[],[],[]]", "[[0],[],[]]", "[[0],[0,0],[]]", "[[0,0],[1],[]]",
		"[[0],[0]]", "[[0],[0],[],[]]", "[[0],[0],[]]x", "[[0],[0],[]][]",
		"[[0],[0],[]]\v", "\f[[0],[0],[]]", "[[0],[0],[]]\x00", "\ufeff[[0],[0],[]]",
		"[[0,],[0],[]]", "[[0],[0,],[]]", "[[0],[0],[],]", "[[0],[0],[[0,0],]]",
		"[[0] [0],[]]", "[[0],[0] []]", "[[0],[0],[[0 1]]]", "[[0],[0],[[0,1][0,2]]]",
		"[[0],[0],[0,0]]", "[[0],[0],[[[0,0]]]]", "[[0],[0],[[]]]", "[[0],[0],[[0]]]",
		"[[0],[0],[[0,0,0]]]", "[[0],[0],[[0,0,]]]", "[[0],[0],[[0,,0]]]",
		"[[-1],[0],[]]", "[[1],[0],[]]", "[[0],[-1000001],[]]", "[[0],[1000001],[]]",
		"[[0],[0],[[-1,0]]]", "[[0],[0],[[1,0]]]", "[[0],[0],[[0,-1]]]",
		"[[0],[0],[[0,1000000000000001]]]", "[[0],[0],[[0,10000000000000000]]]",
		"[[0],[0],[[0,9999999999999999]]]", "[[0],[0],[[0,18446744073709551616]]]",
		"[[0],/*x*/[0],[]]", "[[0],[0],[]]//x", "[[0],{\"cost\":0},[]]",
	} {
		requireBadWorkflow(t, []byte(data))
	}
	for _, token := range []string{
		"", "-", "+0", "00", "-00", "01", "-01", "--0", "- 0", "0 0",
		"0.0", "0e1", "0E+1", "0x0", "0_0", "\"0\"", "null", "false", "[0]",
		"\xff", "\v0", "0\f", "0/*x*/", strings.Repeat("9", 100000),
	} {
		for _, data := range []string{
			"[[" + token + "],[0],[]]",
			"[[0],[" + token + "],[]]",
			"[[0],[0],[[" + token + ",0]]]",
			"[[0],[0],[[0," + token + "]]]",
		} {
			requireBadWorkflow(t, []byte(data))
		}
	}
}

func TestWorkflowArrayLimits(t *testing.T) {
	const n = 200000
	next := make([]int, n)
	next[0] = n - 1
	costs := make([]int64, n)
	costs[n-1] = -1000000
	requests := make([][2]int64, n)
	requests[n-1] = [2]int64{n - 1, 1000000000000000}
	states := "199999," + strings.Repeat("0,", n-2) + "-0"
	charges := strings.Repeat("0,", n-1) + "-1000000"
	pairs := strings.Repeat("[0,0],", n-1) + "[199999,1000000000000000]"
	requireWorkflow(t, []byte("[["+states+"],["+charges+"],["+pairs+"]]"), next, costs, requests)
	requireBadWorkflow(t, []byte("[[0,"+states+"],[0,"+charges+"],[]]"))
	requireBadWorkflow(t, []byte("[["+states+"],["+charges+"],[[0,0],"+pairs+"]]"))
	requireBadWorkflow(t, []byte("[["+states+"],["+charges+"],[[200000,0]]]"))
}

func TestWorkflowByteLimit(t *testing.T) {
	data := bytes.Repeat([]byte{' '}, (16<<20)+1)
	copy(data, "[[0],[0],[]]")
	requireWorkflow(t, data[:len(data)-1], []int{0}, []int64{0}, [][2]int64{})
	requireBadWorkflow(t, data)
}
