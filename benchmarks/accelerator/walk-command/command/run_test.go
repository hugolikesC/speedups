package command_test

import (
	"bytes"
	"strings"
	"testing"

	"speedups.local/walks/command"
	engine "speedups.local/walks/engines/AA"
)

func TestRun(t *testing.T) {
	for data, expected := range map[string]string{
		"[[0],[1],[]]": "[]\n",
		"[[1,2,1],[7,-2,5],[[0,0],[0,1],[0,7],[2,1000000000000000],[0,7]]]": "[[0,0],[1,7],[1,16],[2,1500000000000000],[1,16]]\n",
		"[[0],[-1000000],[[0,1000000000000000]]]":                           "[[0,-1000000000000000000000]]\n",
	} {
		var b bytes.Buffer
		err := command.Run([]string{"-"}, strings.NewReader(data), &b, engine.Solve)
		if err != nil || b.String() != expected {
			t.Fatal(data, b.String(), err)
		}
	}
	for _, data := range []string{"", "[[0],[1],[[0,-5]]]", "[[0],[0],[[1,0]]]", "[[0],[],[]]", "[[0],[null],[]]", "[[0],[0],[]][]"} {
		var b bytes.Buffer
		if command.Run([]string{"-"}, strings.NewReader(data), &b, engine.Solve) == nil || b.Len() != 0 {
			t.Fatal(data)
		}
	}
}
