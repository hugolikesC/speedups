package command_test

import (
	"bytes"
	"fmt"
	"math/big"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"speedups.local/query/command"
	"speedups.local/query/solver"
)

func TestOneResult(t *testing.T) {
	formula := "sum(o[0]*q[2] for o in orders for q in offers if q[1]>=o[3])"
	data := `{"orders":[[2,7,0,6],[3,8,0,9]],"offers":[[1,6,100,0],[2,10,150,0]]}`
	file := filepath.Join(t.TempDir(), "tables.json")
	if err := os.WriteFile(file, []byte(data), 0600); err != nil {
		t.Fatal(err)
	}
	for _, path := range []string{"-", file} {
		var result bytes.Buffer
		err := command.Run([]string{formula, path}, strings.NewReader(data), &result, solver.Solve)
		if err != nil || result.String() != "950\n" {
			t.Fatal(err, result.String())
		}
	}
}

func TestWide(t *testing.T) {
	fields := strings.TrimSuffix(strings.Repeat("x[0]*", 29), "*")
	src := "sum(" + fields + " for x in items)"
	data := `{"items":[[-1000000,0,0,0],[-1000000,0,0,0],[1,2,3,4]]}`
	var result bytes.Buffer
	err := command.Run([]string{src, "-"}, strings.NewReader(data), &result, solver.Solve)
	z := new(big.Int).Exp(big.NewInt(-1000000), big.NewInt(29), nil)
	z.Lsh(z, 1).Add(z, big.NewInt(1))
	if err != nil || result.String() != fmt.Sprintln(z) {
		t.Fatal(err, result.String())
	}
}
func TestEmptyAndInvalid(t *testing.T) {
	cases := []struct{ src, raw, want string }{
		{"sum(x[1] for x in a)", `{"a":[]}`, "0\n"},
		{"sum(a[1] for a in a)", `{"a":[]}`, ""},
		{"sum(x[1] for x in a)", `{"a":[[1,2,3]]}`, ""},
		{"sum(x[1] for x in a)", `{"a":[[1,2,3,4]]} "`, ""},
		{"sum(y[1] for x in a for y in b)", `{"a":[],"b":[[0,1,2,1000001]]}`, ""},
		{"sum(1 for x in a)", `{"a":[[1,1,1,1],[1,1,1,1]]}`, "2\n"},
	}
	for _, tc := range cases {
		var result bytes.Buffer
		err := command.Run([]string{tc.src, "-"}, strings.NewReader(tc.raw), &result, solver.Solve)
		if (err == nil) != (tc.want != "") || result.String() != tc.want {
			t.Fatal(err, result.String(), tc.src)
		}
	}
}
