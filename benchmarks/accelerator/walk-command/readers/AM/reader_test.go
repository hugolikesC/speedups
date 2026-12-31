package parser

import (
	"bytes"
	"encoding/json"
	"slices"
	"strconv"
	"strings"
	"testing"
)

func accept(t *testing.T, src []byte, next []int, cost []int64, pairs [][2]int64) {
	t.Helper()
	original := bytes.Clone(src)
	n, c, q, ok := Read(src)
	if !bytes.Equal(src, original) {
		t.Fatal("valid input was modified")
	}
	if !ok || n == nil || c == nil || q == nil ||
		!slices.Equal(n, next) || !slices.Equal(c, cost) || !slices.Equal(q, pairs) {
		t.Fatalf("incorrect successful read of %d bytes beginning %q", len(src), src[:min(len(src), 96)])
	}
}

func reject(t *testing.T, src []byte) {
	t.Helper()
	original := bytes.Clone(src)
	n, c, q, ok := Read(src)
	if !bytes.Equal(original, src) {
		t.Fatal("invalid input was modified")
	}
	if ok || n != nil || c != nil || q != nil {
		t.Fatalf("invalid input returned success or partial slices for %q", src[:min(len(src), 96)])
	}
}

func encode(t *testing.T, next []int, cost []int64, q [][2]int64) []byte {
	t.Helper()
	data, err := json.Marshal([3]any{next, cost, q})
	if err != nil {
		t.Fatal(err)
	}
	return data
}

func TestExamples(t *testing.T) {
	accept(t, []byte("[[0],[0],[]]"), []int{0}, []int64{0}, [][2]int64{})
	accept(t, []byte("[[1,0],[10,-2],[[0,8],[1,0]]]"),
		[]int{1, 0}, []int64{10, -2}, [][2]int64{{0, 8}, {1, 0}})
	accept(t, []byte(" \r\n[\t[ -0 ] ,\n[ -0\r], [ [ -0,\t-0 ] ] ] \r\n"),
		[]int{0}, []int64{0}, [][2]int64{{0, 0}})
	accept(t, []byte("[[1,-0],[1000000,-1000000],[[1,1000000000000000],[0,999999999999999],[1,1000000000000000]]]"),
		[]int{1, 0}, []int64{1000000, -1000000},
		[][2]int64{{1, 1000000000000000}, {0, 999999999999999}, {1, 1000000000000000}})
}

func TestGenerated(t *testing.T) {
	for seed := 0; seed < 640; seed++ {
		size := 1 + (13*seed)%37
		next := make([]int, size)
		cost := make([]int64, size)
		for i := range next {
			next[i] = (i*i + seed*3 + 1) % size
			cost[i] = int64((seed*7919+i*104729)%2000001) - 1000000
			if (i+seed)%11 == 0 {
				cost[i] = 0
			}
		}
		pairs := make([][2]int64, (17*seed)%31)
		for i := range pairs {
			ticks := (int64(seed+1)*930517931997 + int64(i)*3305191) % 1000000000000001
			if i%3 == 0 {
				ticks = int64(i)
			}
			pairs[i] = [2]int64{int64((i*11 + seed) % size), ticks}
		}
		raw := encode(t, next, cost, pairs)
		accept(t, raw, next, cost, pairs)
		// Exercise whitespace independently at every punctuation mark.
		if seed%4 == 0 {
			var spaced []byte
			for _, b := range raw {
				switch b {
				case '[', ']', ',':
					spaced = append(spaced, '\t', '\r', b, ' ', '\n')
				default:
					spaced = append(spaced, b)
				}
			}
			accept(t, spaced, next, cost, pairs)
		}
	}
}

func TestDecimalLengths(t *testing.T) {
	next := []int{0}
	cost := []int64{-1}
	var pairs [][2]int64
	for power := int64(1); power <= 1000000000000000; power *= 10 {
		pairs = append(pairs, [2]int64{0, power - 1}, [2]int64{0, power})
	}
	accept(t, encode(t, next, cost, pairs), next, cost, pairs)
}

func TestInvalidForms(t *testing.T) {
	reject(t, nil)
	for _, bad := range []string{
		"", " ", "null", "{}", "[]", "[[]]", "[[],[],[]]",
		"[[0],[],[]]", "[[0],[0]]", "[[0],[0],[],[]]", "[[0],[0],[]]0",
		"[[0],[0],[]] []", "[[0],[0],[]]\x00", "\ufeff[[0],[0],[]]",
		"[[0],[0],[]]//done", "[[0],[0]/*hello*/,[]]", "[[0],[0],\v[]]",
		"[[0],[0],\f[]]", "[[0],[0],\u00a0[]]", "[[0] [0],[]]",
		"[[0],[0] []]", "[[0];[0],[]]", "[[0],[0],[] ,]",
		"[[0,],[0],[]]", "[[0],[0,],[]]", "[[,0],[0],[]]",
		"[[0,,0],[0,0],[]]", "[[0],[1,2],[]]", "[[0,0],[0],[]]",
		"[[0],[0],0]", "[[0],[0],[0,0]]", "[[0],[0],[[]]]",
		"[[0],[0],[[0]]]", "[[0],[0],[[0,0,0]]]", "[[0],[0],[[0 0]]]",
		"[[0],[0],[[0,0],]]", "[[0],[0],[[0,0][0,1]]]", "[[0],[0],[[0,0],,[0,1]]]",
		"[[0],[0],[[[0,0]]]]", "[[0],[0],[[0,0,]]]", "[[[0]],[0],[]]",
		"[[1],[0],[]]", "[[-1],[0],[]]", "[[0,2],[0,1],[]]",
		"[[0],[1000001],[]]", "[[0],[-1000001],[]]", "[[0],[0],[[1,0]]]",
		"[[0],[0],[[-1,0]]]", "[[0],[0],[[0,-1]]]", "[[0],[0],[[0,1000000000000001]]]",
		"[[0],[0],[[0,9999999999999999]]]", "[[0],[0],[[0,10000000000000000]]]",
	} {
		reject(t, []byte(bad))
	}
	for _, token := range []string{
		"", "-", "+0", "00", "-00", "01", "-01", "- 0", "-\n0", "--1",
		"1.0", ".1", "0e0", "0E+1", "0 0", "0x0", "1_0", "true", "null",
		"NaN", "\"0\"", "[]", "{}", "０", "\x000", "\v0", "0\f",
		"9223372036854775808", "-9223372036854775809", "18446744073709551616",
		strings.Repeat("9", 65536), "-" + strings.Repeat("0", 65536),
	} {
		reject(t, []byte("[["+token+"],[0],[]]"))
		reject(t, []byte("[[0],["+token+"],[]]"))
		reject(t, []byte("[[0],[0],[["+token+",0]]]"))
		reject(t, []byte("[[0],[0],[[0,"+token+"]]]"))
	}
}

func TestEveryTruncation(t *testing.T) {
	raw := []byte("[[1,-0],[1000000,-1000000],[[0,123456789012345],[1,1000000000000000]]]")
	for i := range raw {
		reject(t, raw[:i:i])
	}
}

func TestEveryByteInsideLongNumber(t *testing.T) {
	const digits = "123456789012345"
	raw := []byte("[[0],[0],[[0," + digits + "]]]")
	begin := bytes.Index(raw, []byte(digits))
	for j := 1; j <= 8; j++ {
		for v := 0; v < 256; v++ {
			c := byte(v)
			raw[begin+j] = c
			if c < '0' || c > '9' {
				reject(t, raw)
				continue
			}
			want, err := strconv.ParseInt(string(raw[begin:begin+len(digits)]), 10, 64)
			if err != nil {
				t.Fatal(err)
			}
			accept(t, raw, []int{0}, []int64{0}, [][2]int64{{0, want}})
		}
		raw[begin+j] = digits[j]
	}
}

func TestCountBounds(t *testing.T) {
	const limit = 200000
	next := make([]int, limit)
	cost := make([]int64, limit)
	queries := make([][2]int64, limit)
	for i := range next {
		next[i] = limit - i - 1
		cost[i] = int64(i%31) - 15
		queries[i] = [2]int64{int64(i), int64(i * 3)}
	}
	queries[limit-1][1] = 1000000000000000
	accept(t, encode(t, next, cost, queries), next, cost, queries)
	oneTooMany := strings.Repeat("0,", limit) + "0"
	reject(t, []byte("[["+oneTooMany+"],["+oneTooMany+"],[]]"))
	reject(t, []byte("[[0],[0],["+strings.Repeat("[0,0],", limit)+"[0,0]]]"))
}

func TestByteLimit(t *testing.T) {
	const limit = 16 << 20
	raw := bytes.Repeat([]byte{' '}, limit+1)
	copy(raw, "[[0],[0],[]]")
	accept(t, raw[:limit], []int{0}, []int64{0}, [][2]int64{})
	reject(t, raw)
}
