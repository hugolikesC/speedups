package formula

import (
	"fmt"
	"math/big"
	"testing"
)

func TestReadAndAdd(t *testing.T) {
	cases := [][3]string{
		{"sum(x*x if x<cut else x+2 for x in range(n))", `{"n":5,"cut":3}`, "16"},
		{"sum(((items+x+box-1)//box)*(price+rise*x) for x in range(n))", `{"n":5,"items":9,"box":5,"price":10,"rise":2}`, "188"},
		{"sum(1 for x in range(n) if x//2 > (x-1)//2)", `{"n":1000000000000000}`, "500000000000000"},
		{"sum(x*y for x in range(n) for y in range(h) if x+y <= limit)", `{"n":8,"h":8,"limit":7}`, "126"},
		{"sum(1 for x in range(n) for y in range(h) if x == y and y > 0)", `{"n":1000000000000000,"h":1000000000000000}`, "999999999999999"},
		{"sum((x-7)//3 for x in range(n))", `{"n":5}`, "-10"},
		{"sum(1 for x in range(n) if -x//3 == (-x)//3)", `{"n":5000}`, "5000"},
		{"sum(5 for x in range(n) if (x-2)**2 == 0)", `{"n":7}`, "5"},
		{"sum(-x**2 for x in range(n))", `{"n":4}`, "-14"},
		{"sum(1 for x in range(n) for y in range(h))", `{"n":0,"h":1000000000000000}`, "0"},
		{" (sum(((-1 if x==0 else 2)) for x in range(n))) ", `{"n":3}`, "3"},
		{"sum(x**2-x*x for x in range(n))", `{"n":1000000000000000}`, "0"},
		{"sum(1 for x in range(n) for y in range(h) if x > y and x <= y+1)", `{"n":9,"h":8}`, "8"},
	}
	for _, c := range cases {
		got, err := SumJSON(c[0], []byte(c[1]))
		if err != nil || got.String() != c[2] {
			t.Errorf("%s with %s: %v %v, expected %s", c[0], c[1], got, err, c[2])
		}
	}
}

func TestGuardEndpoints(t *testing.T) {
	// Full-range prefixes cancel at two isolated points well beyond the
	// range of a machine-sized charge. Compare with separate point values.
	const n = 1_000_000_000_000_000
	for _, cut := range []int64{0, 1, n - 1, n} {
		p := map[string]int64{"n": n, "cut": cut}
		v, err := Sum("sum(x**3-2*x+5 for x in range(n) if x==cut)", p)
		want := new(big.Int)
		if cut < n {
			want.Exp(big.NewInt(cut), big.NewInt(3), nil)
			want.Add(want, big.NewInt(5-2*cut))
		}
		if err != nil || v.Cmp(want) != 0 {
			t.Errorf("cut %d got %v, expected %v: %v", cut, v, want, err)
		}
	}
}

func TestBadFormulas(t *testing.T) {
	for _, payment := range []string{
		"x**4", "x**(1+1)", "x*x*x*x", "x%2", "x//0", "x//-1", "x//(1+2)",
		"1//2+x//3", "(x//2)//3", "(x*x)//3", "x//3 if (0+x//3)>x//4 else 1",
		"1 if x//2 < 3 else x", "x if x<2<3 else 0", "x if x*x*x>0 else 1",
		"0 if x>=0 else 1000001", "1000000000000001-1000000000000000",
		"01", "1.0", "True", "abs(x)", "y", "x/3", "n[0]", "0x20", "x #",
		"((1000000000000000+1)-1000000000000000)", "x**2**3", "1 // (2**2)",
	} {
		source := fmt.Sprintf("sum(%s for x in range(n))", payment)
		if v, e := SumJSON(source, []byte(`{"n":5}`)); e == nil || v != nil {
			t.Errorf("accepted %s", payment)
		}
	}
	for _, s := range []string{"", "sum(x for x in range(0,n))", "sum(x for x in range(n) if x==1 if x<3)",
		"sum(x for x in range(n) for y in range(h) if y!=x)",
		"sum(x//2 for x in range(n) for y in range(h))",
		"sum(x for x in range(n) for y in range(h) if y*x==1)",
		"sum(x if y==0 else 5 for x in range(n) for y in range(h))"} {
		if _, e := SumJSON(s, []byte(`{"n":0,"h":10}`)); e == nil {
			t.Errorf("accepted %q", s)
		}
	}
}

func TestBadParameters(t *testing.T) {
	for _, p := range []string{`{}`, `{"n":null}`, `{"n":0,"n":2}`, `{"n":3,"\u006e":4}`, `{"n":1.0}`,
		`{"n":1e1}`, `{"n":1,"m":2}`, `{"n":-1}`, `{"n":false}`, `{"n":"20"}`, `{"n":1000000000000001}`,
		`[]`, `{"n":4}{}`, `{"n":4,}`, `{"n":[] }`, `{"n": [}`, `{"n":2`} {
		if _, err := SumJSON("sum(x for x in range(n))", []byte(p)); err == nil {
			t.Errorf("accepted %q", p)
		}
	}
}
