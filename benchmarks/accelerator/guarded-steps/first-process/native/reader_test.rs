// rustc --edition 2021 --test reader_test.rs -o reader_test
// ./reader_test
mod reader;
use reader::{read_rules, Expr, Rule, Rules, Stmt};

const INIT: &str = "def initial(seed):\n    return seed,\n";
const STEP: &str = "def step(x):\n    return x,\n";

fn program(body: &str) -> String {
    format!("{INIT}def step(x):\n    {body}\n")
}
fn invalid(source: &str) {
    let error = read_rules(source).expect_err("invalid rule accepted");
    assert!(error.starts_with("Rule line "), "{error}");
}
fn rhs(s: &str) -> Expr {
    let ast = read_rules(&program(&format!("x = {s}\n    return x,"))).unwrap();
    match ast.step.body.into_iter().next().unwrap() {
        Stmt::Set(_, expr) => expr,
        other => panic!("unexpected statement {other:?}"),
    }
}
fn v(name: &str) -> Expr {
    Expr::Var(name.into())
}
fn n(value: &str) -> Expr {
    Expr::Int(value.into())
}
fn binary(op: &str, a: Expr, b: Expr) -> Expr {
    Expr::Binary(op.into(), Box::new(a), Box::new(b))
}
fn choose(test: Expr, yes: Expr, no: Expr) -> Expr {
    Expr::If(Box::new(test), Box::new(yes), Box::new(no))
}

#[test]
fn complete_tree_and_descriptive_text() {
    let text = r#""""Documentation
def step(fake):
    return fake
"""
def step_extra(a):
    ???
def step(
   x, # )
   y,
):
    if x:
        y += 2
    elif not (y == 0):
        x *= -y
    else:
        x = y if y else 1
    return (x), y
def control(*args):
    return callable()[42]
    def initial(no):
        return no
def initial(seed):
    return ((9_007_199_254_740_993,
             seed, # )
    ))
other = '''
def step(fake):
'''
"#;
    let expected = Rules {
        initial: Rule {
            params: vec!["seed".into()],
            body: vec![Stmt::Return(vec![n("9007199254740993"), v("seed")])],
        },
        step: Rule {
            params: vec!["x".into(), "y".into()],
            body: vec![
                Stmt::If(
                    v("x"),
                    vec![Stmt::Set("y".into(), binary("+", v("y"), n("2")))],
                    vec![Stmt::If(
                        Expr::Not(Box::new(binary("==", v("y"), n("0")))),
                        vec![Stmt::Set(
                            "x".into(),
                            binary("*", v("x"), Expr::Neg(Box::new(v("y")))),
                        )],
                        vec![Stmt::Set("x".into(), choose(v("y"), v("y"), n("1")))],
                    )],
                ),
                Stmt::Return(vec![v("x"), v("y")]),
            ],
        },
    };
    for eol in ["\n", "\r\n", "\r"] {
        assert_eq!(read_rules(&text.replace('\n', eol)).unwrap(), expected);
    }
}

#[test]
fn precedence_and_augmented_assignments() {
    assert_eq!(
        rhs("1 - 2 - 3 * 4 // 5 % 6"),
        binary(
            "-",
            binary("-", n("1"), n("2")),
            binary(
                "%",
                binary("//", binary("*", n("3"), n("4")), n("5")),
                n("6")
            )
        )
    );
    assert_eq!(
        rhs("1 if not x < 2 and x or 0 else 2 if x else 3"),
        choose(
            binary(
                "or",
                binary(
                    "and",
                    Expr::Not(Box::new(binary("<", v("x"), n("2")))),
                    v("x")
                ),
                n("0")
            ),
            n("1"),
            choose(v("x"), n("2"), n("3"))
        )
    );
    for op in ["+", "-", "*", "//", "%"] {
        let source = program(&format!("x {op}= 1 + 2\n    return x"));
        let ast = read_rules(&source).unwrap();
        assert_eq!(
            ast.step.body[0],
            Stmt::Set("x".into(), binary(op, v("x"), binary("+", n("1"), n("2"))))
        );
    }
    for op in ["==", "!=", "<", ">", "<=", ">="] {
        assert_eq!(rhs(&format!("x {op} 1")), binary(op, v("x"), n("1")));
        invalid(&program(&format!("if x {op} 1 < 2:\n        return x")));
    }
}

#[test]
fn invalid_programs() {
    for source in ["", INIT, STEP] {
        invalid(source);
    }
    for source in [
        format!("{INIT}{STEP}{INIT}"),
        format!("{INIT}{STEP}{STEP}"),
        format!(" {INIT}{STEP}"),
        format!("{INIT} {STEP}"),
    ] {
        invalid(&source);
    }
    for bad in [
        "def step(x,x):\n    return x,x",
        "def step():\n    return 1",
        "def step(x=2):\n    return 0",
        "def step(1x):\n    return x",
        "def step(x): return x",
        "def step(x):\n   return x",
        "def step(x):\n\treturn x",
        "def step(x):\n        return x",
        "def step(x):\n    x = 1",
        "def step(x,y):\n    return x,y",
        "def step(x):\n    # empty",
    ] {
        invalid(&format!("{INIT}{bad}"));
    }
    for body in [
        "return ()",
        "return (x,),",
        "return x,,",
        "return x, y",
        "x,y=y,x\n    return x",
        "else:\n        return x",
        "if x:\n    return x",
        "if x: return x",
        "if x:\n            return x",
        "if x:\n        return x\n    else x:\n        return x",
        "if x:\n        return x\n    else:\n        return x\n    elif y:\n        return x",
    ] {
        invalid(&program(body));
    }
    for bad in [
        "0_0",
        "007",
        "1__2",
        "1_",
        "1a",
        "0x11",
        ".5",
        "3.14",
        "1e4",
        "-not x",
        "x + not x",
        "x or",
        "x if x",
        "1 if x if x else x else 3",
        "x[0]",
        "(x,y)",
        "x()",
        "x ** 2",
        "x / 2",
        "x$",
        "π",
        "x\t+ 1",
        "x # hidden\n    ???",
        "x; return x",
        "(x",
        "x)",
        "",
    ] {
        invalid(&program(&format!("x = {bad}\n    return x")));
    }
    for bad in [
        "while",
        "and",
        "or",
        "not",
        "None",
        "True",
        "False",
        "async",
        "if",
        "def",
        "import",
        "__debug__",
    ] {
        invalid(&format!("{INIT}def step({bad}):\n    return 0"));
        invalid(&program(&format!("{bad} = 1\n    return x")));
    }
}

#[test]
fn width_and_depth_bounds() {
    for width in [16, 17] {
        let vars = (0..width)
            .map(|i| format!("x{i}"))
            .collect::<Vec<_>>()
            .join(",");
        let fields = vec!["seed"; width].join(",");
        let text = format!(
            "def initial(seed):\n    return {fields}\ndef step({vars},):\n    return ({vars},)"
        );
        assert_eq!(read_rules(&text).is_ok(), width == 16);
    }
    for (at_limit, beyond) in [
        ("7".repeat(256), "7".repeat(257)),
        ("v".repeat(128), "v".repeat(129)),
        (
            format!("{}1{}", "(".repeat(48), ")".repeat(48)),
            format!("{}1{}", "(".repeat(49), ")".repeat(49)),
        ),
        (
            format!("{}1", "-".repeat(95)),
            format!("{}1", "-".repeat(96)),
        ),
        (
            format!("{}1", "1+".repeat(95)),
            format!("{}1", "1+".repeat(96)),
        ),
    ] {
        rhs(&at_limit);
        invalid(&program(&format!("x = {beyond}\n    return x")));
    }
    for n in [32, 33] {
        let chain = format!(
            "if x:\n        return x\n{}",
            "    elif x:\n        return x\n".repeat(n - 1)
        );
        assert_eq!(read_rules(&program(&chain)).is_ok(), n == 32);
    }
}

#[test]
fn input_and_token_bounds() {
    let source = format!("{INIT}{STEP}#🪶");
    let exact = format!(
        "{source}{}",
        " ".repeat(262144 - source.encode_utf16().count())
    );
    assert!(read_rules(&exact).is_ok());
    invalid(&format!("{exact} "));
    let exact = program(&format!(
        "{}x = 1 + 1\n    return x,",
        "x = 1\n    ".repeat(10915)
    ));
    assert!(read_rules(&exact).is_ok());
    invalid(&exact.replace("return x,", "return -x,"));
}
