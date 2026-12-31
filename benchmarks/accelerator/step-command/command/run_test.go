package command_test

import (
	"bytes"
	"math/big"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"speedups.local/steps/command"
	"speedups.local/steps/solver"
)

func TestOneRun(t *testing.T) {
	for _, test := range []struct{ raw, out string }{
		{"[[10,0],[[[1,0,3],[1,1,3]],[[1,0,-1],[1,1,-1]]],3]", "[15,40]"},
		{"[[7],[[[-1,2]]],0]", "[7]"},
		{"[[7],[[[-1,2]]],999999999999999]", "[-5]"},
		{"[[5],[[[1,1000000]]],1000000000000000]", "[1000000000000000000005]"},
		{"[[1,2],[[[0,1,0],[1,0,0]]],17]", "[2,1]"},
		{"[[1],[[[2,0]]],4095]", "[" + new(big.Int).Lsh(big.NewInt(1), 4095).String() + "]"},
	} {
		path := filepath.Join(t.TempDir(), "job.json")
		if err := os.WriteFile(path, []byte(test.raw), 0600); err != nil {
			t.Fatal(err)
		}
		for _, file := range []string{path, "-"} {
			var result bytes.Buffer
			err := command.Run([]string{file}, strings.NewReader(test.raw), &result, solver.Solve)
			if err != nil || result.String() != test.out+"\n" {
				t.Fatal(err, result.String(), test.out)
			}
		}
	}
}

func TestRejected(t *testing.T) {
	for _, raw := range []string{"[]", "[[1],[[[1,2]]]]", "[[1],[[[1,2]]],0,1]", "[[],[],0]", "[[2],[],0]", "[[2],[[]],0]", "[[1],[[[1]]],1]", "[[1],[[[1,2]]],-1]", "[[1],[[[1,2]]],1000000000000001]", "[[1000001],[[[1,2]]],0]", "[[1],[[[1,-1000001]]],1]", "[[1],[[[1,0]]],0.0]", "[[1],[[[1,0]]],1e1]", "[[1],[[[1,null]]],1]", "[[null],[[[1,2]]],1]", "[[1],[[[1,2]]],null]", "[[1],[[[1,2]]],1][]", "[[1],[[[2,0]]],4096]", "[[1],[[[2,0]]],1000000000000000]", strings.Repeat(" ", 128<<10) + "[[1],[[[1,2]]],1]"} {
		var output bytes.Buffer
		if command.Run([]string{"-"}, strings.NewReader(raw), &output, solver.Solve) == nil || output.Len() != 0 {
			t.Fatalf("accepted %q", raw[:min(70, len(raw))])
		}
	}
}
