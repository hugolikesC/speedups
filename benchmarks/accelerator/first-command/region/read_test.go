package region

import (
	"math/big"
	"strings"
	"testing"
)

func TestExtremeGrid(t *testing.T) {
	var unit = [10]int64{1}
	val := new(big.Int).Mul(big.NewInt(limit), big.NewInt(limit))
	rules := []Rule{{limit, 0, new(big.Int).Set(val)}, {0, limit, new(big.Int).Set(val)}}
	v, err := Grid(limit, limit, rules, unit)
	if err != nil || v.Cmp(val) != 0 {
		t.Fatal(v, err)
	}
	v.SetInt64(5)
	if rules[0].W.Cmp(val) != 0 || rules[1].W.Cmp(val) != 0 {
		t.Fatal("aliased bound")
	}
	if _, err = Grid(0, 0, []Rule{{}}, unit); err == nil {
		t.Fatal("nil bound")
	}
	for _, s := range []string{`[-0,1,[],[1,0,0,0,0,0,0,0,0,0]]`, `[0,1,[[1,0,-1000000000000000000000000000000]],[1,0,0,0,0,0,0,0,0,0]]`} {
		if a, e := GridJSON([]byte(" \t" + s + "\r\n")); e != nil || a.Sign() != 0 {
			t.Fatal(s, e, a)
		}
	}
}
func TestExtremeSchedule(t *testing.T) {
	yes := [10]int64{1}
	no := [10]int64{-1}
	for _, k := range []string{"<", "<=", "==", "!=", ">=", ">"} {
		v, err := Paired(limit, Line{limit, limit, 1}, k, Line{-limit, -limit, 1}, yes, no)
		want := limit
		if k == "==" || k == "<" || k == "<=" {
			want = -limit
		}
		if err != nil || v.Cmp(big.NewInt(want)) != 0 {
			t.Fatal(k, err, v)
		}
	}
	s := `[ 2, [1,0,1], "\u003d\u003d", [1,0,1], [1,0,0,0,0,0,0,0,0,0], [0,0,0,0,0,0,0,0,0,0]]`
	if a, e := PairedJSON([]byte(s)); e != nil || a.Int64() != 2 {
		t.Fatal(e, a)
	}
	if _, e := PairedJSON([]byte(strings.Replace(s, "[1,0,1]", "[1,0,1.0]", 1))); e == nil {
		t.Fatal("invalid divisor")
	}
}
