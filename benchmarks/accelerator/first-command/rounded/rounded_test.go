package rounded

import (
	"bytes"
	"encoding/json"
	"fmt"
	"math"
	"math/big"
	"math/rand"
	"os"
	"testing"
)

func direct(n, a, b, d int64, weights [10]int64) *big.Int {
	var total big.Int
	for i := int64(0); i < n; i++ {
		x := big.NewInt(i)
		slope := new(big.Int).Mul(big.NewInt(a), x)
		y := new(big.Int).Div(slope.Add(slope, big.NewInt(b)), big.NewInt(d))
		offset := 0
		for power := int64(0); power <= 3; power++ {
			for j := int64(0); j <= power; j++ {
				term := big.NewInt(weights[offset])
				term.Mul(term, new(big.Int).Exp(x, big.NewInt(power-j), nil))
				term.Mul(term, new(big.Int).Exp(y, big.NewInt(j), nil))
				total.Add(&total, term)
				offset++
			}
		}
	}
	return &total
}

func TestKnown(t *testing.T) {
	cases := []struct{ input, want string }{
		{"[5,1,13,5,[0,0,10,0,2,0,0,0,0,0]]", "188"},
		{"[0,-1000000000000000,5,1000000000000000,[0,0,1,0,0,0,0,0,0,0]]", "0"},
		{"[3,-1,-1,2,[0,0,1,0,0,0,0,0,0,0]]", "-4"},
		{"[1000000000000000,1,0,2,[0,0,1,0,0,0,0,0,0,0]]", "249999999999999500000000000000"},
		{"[37,-19,-8,31,[0,0,0,0,0,0,0,1,0,0]]", "-284452"},
		{" [ 1, -0, 12 , 4, [0,0,0,0,0,0,0,0,0,-1]\n] \r\n", "-27"},
	}
	for _, tc := range cases {
		got, err := Sum([]byte(tc.input))
		if err != nil || got.String() != tc.want {
			t.Fatalf("%s got %v %v", tc.input, got, err)
		}
		got.SetInt64(0)
		again, err := Sum([]byte(tc.input))
		if err != nil || again.String() != tc.want {
			t.Fatal("shared result")
		}
	}
}

func TestValidRandom(t *testing.T) {
	rng := rand.New(rand.NewSource(940118))
	for i := 0; i < 720; i++ {
		n := rng.Int63n(48)
		extreme := []int64{-bound, bound, -1, 0, 1, rng.Int63n(2*bound+1) - bound}
		a, b := extreme[rng.Intn(len(extreme))], extreme[rng.Intn(len(extreme))]
		d := []int64{1, 2, 3, 17, bound, rng.Int63n(bound) + 1}[rng.Intn(6)]
		var w [10]int64
		for j := range w {
			w[j] = rng.Int63n(2*maxWeight+1) - maxWeight
		}
		if i%3 == 0 {
			w = [10]int64{}
			w[i%10] = maxWeight
		}
		want := direct(n, a, b, d, w)
		raw, _ := json.Marshal([]any{n, a, b, d, w})
		got, err := Sum(raw)
		if err != nil || got.Cmp(want) != 0 {
			t.Fatalf("%s got %v want %v error %v", raw, got, want, err)
		}
	}
}

func TestLimits(t *testing.T) {
	good := []byte("[1,2,3,4,[0,0,0,0,0,0,0,0,0,0]]")
	pad := append(append([]byte{}, good...), bytes.Repeat([]byte{' '}, MaxBytes-len(good))...)
	if _, err := Sum(pad); err != nil {
		t.Fatal(err)
	}
	if _, err := Sum(append(pad, ' ')); err == nil {
		t.Fatal("accepted oversized")
	}
	for _, invalid := range []string{"", "null", "[]", "true", "{}", "[0]", "[0,0,0,1,[]]", string(good) + "[]", string(good) + ",", "[0,0,0,1,[0,0,0,0,0,0,0,0,0,0,0]]", "[0,0,0,1,[0,0,0,0,0,0,0,0,0,0],2]"} {
		if _, err := Sum([]byte(invalid)); err == nil {
			t.Fatalf("accepted %q", invalid)
		}
	}
	for _, token := range []string{"", "+1", "- 1", "null", "true", "[]", "--2", "1e2", "0.5", "01", "-00", "-", "1 0", "1000000000000001", "-1000000000000001", "-12345678901234567890123", "\"5\""} {
		raw := fmt.Sprintf("[0,%s,0,1,[0,0,0,0,0,0,0,0,0,0]]", token)
		if _, err := Sum([]byte(raw)); err == nil {
			t.Fatal(token)
		}
	}
	for _, bad := range [][4]int64{{-1, 0, 0, 1}, {bound + 1, 0, 0, 1}, {0, math.MinInt64, 0, 1}, {0, 0, math.MaxInt64, 1}, {1, 2, 3, 0}, {0, 0, 0, bound + 1}} {
		if _, err := Calculate(bad[0], bad[1], bad[2], bad[3], [10]int64{}); err == nil {
			t.Fatal(bad)
		}
	}
	for i := 0; i < 10; i++ {
		var c [10]int64
		c[i] = -maxWeight - 1
		if _, err := Calculate(0, 0, 0, 1, c); err == nil {
			t.Fatal(i)
		}
	}
}

func TestReferenceCorpus(t *testing.T) {
	filename := os.Getenv("SPEEDUPS_ROUNDED_CASES")
	if filename == "" {
		t.Skip("set SPEEDUPS_ROUNDED_CASES to the optional reference file")
	}
	data, err := os.ReadFile(filename)
	if err != nil {
		t.Fatal(err)
	}
	lines := bytes.Split(bytes.TrimSpace(data), []byte{'\n'})
	if len(lines) < 1 {
		t.Fatal("empty reference")
	}
	for i, line := range lines {
		body, want, ok := bytes.Cut(line, []byte{'\t'})
		got, err := Sum(body)
		if !ok || err != nil || got.String() != string(want) {
			t.Fatalf("case %d got %v want %s error %v", i, got, want, err)
		}
	}
}
