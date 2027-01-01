use crate::{
    compiler::{compile, Compiled},
    integer,
    reader::read_rules,
};

const LIMITS: [i64; 21] = [
    i64::MIN,
    i64::MIN + 1,
    -4294967296,
    -3037000500,
    -3037000499,
    -77,
    -64,
    -3,
    -2,
    -1,
    0,
    1,
    2,
    3,
    63,
    64,
    3037000499,
    3037000500,
    4294967296,
    i64::MAX - 1,
    i64::MAX,
];

fn one(text: &str) -> String {
    format!(
        "def initial(seed):\n    return seed,\ndef step(x):\n    {}\n",
        text.replace('\n', "\n    ")
    )
}
fn load(text: &str) -> Compiled {
    compile(&read_rules(text).unwrap()).unwrap()
}

fn expected(op: &str, a: i64, b: i64) -> Option<i64> {
    let (x, y) = (a as i128, b as i128);
    let answer = match op {
        "+" => x + y,
        "-" => x - y,
        "*" => x * y,
        "//" | "%" if y == 0 => return None,
        "//" | "%" => {
            let q = x / y - i128::from((x < 0) != (y < 0) && x % y != 0);
            if op == "//" {
                q
            } else {
                x - y * q
            }
        }
        _ => panic!("unknown operator"),
    };
    i64::try_from(answer).ok()
}

#[test]
fn all_pairs_against_i128() {
    let mut pairs = 0;
    for op in ["+", "-", "*", "//", "%"] {
        for y in LIMITS {
            for y_expr in [y.to_string(), format!("{y} if x == x else x")] {
                for (a, b) in [("x", "y"), ("y", "x")] {
                    let program = one(&format!("y = {y_expr}\nreturn {a} {op} {b},"));
                    let engine = load(&program);
                    for x in LIMITS {
                        let (l, r) = if a == "x" { (x, y) } else { (y, x) };
                        let want = expected(op, l, r).map(|w| vec![w]);
                        assert_eq!(engine.run(x, 1).ok(), want, "{l} {op} {r}");
                        pairs += 1;
                    }
                    engine.release();
                }
            }
        }
    }
    assert_eq!(pairs, 8820);
}

#[test]
fn short_circuits_and_errors() {
    for example in [
        "if x:\n    y = x\nreturn y,",
        "return missing,",
        "return 1,\nx += 1",
        "if x:\n    return 1,\nreturn x,",
        "return x == x,",
        "return not x,",
        "return 9223372036854775808,",
        "return -9223372036854775809,",
    ] {
        let ast = read_rules(&one(example)).unwrap();
        assert!(compile(&ast).is_err(), "{example}");
    }
    for expr in [
        "0 * (x + 1)",
        "(x + 1) - 1",
        "(x * 2) % 5",
        "1 // (x - x)",
        "x % 0",
    ] {
        let engine = load(&one(&format!("return {expr},")));
        assert!(engine.run(i64::MAX, 1).is_err());
        assert_eq!(engine.run(i64::MAX, 0).unwrap(), vec![i64::MAX]);
        engine.release();
    }
    let engine=load(&one("if x == 0 or x > 0 and 5 // x >= 0:\n    x += 1\nelse:\n    x = -x if x != 0 else 1 % 0\nreturn x,"));
    assert_eq!(engine.run(0, 3).unwrap(), vec![3]);
    assert_eq!(engine.run(-100, 1).unwrap(), vec![100]);
    assert!(engine.run(i64::MIN, 1).is_err());
    assert!(engine.run(0, -1).is_err());
    assert!(engine.run(0, 100000001).is_err());
    engine.release();
    let engine = load(&one("if (x > 0 if x else 1 == 1):\n    x += 1\nreturn x,"));
    assert_eq!(engine.run(0, 11).unwrap(), vec![11]);
    engine.release();
    for input in [
        "01",
        "0x1",
        "-",
        "-003",
        " 4",
        "5.1",
        "1\n",
        "+1",
        "9223372036854775808",
    ] {
        assert!(integer(input).is_err());
    }
}

#[test]
fn branch_merges_and_simultaneous_fields() {
    let engine=load("def initial(seed):\n    return seed, 2, 3, 4\ndef step(a, b, c, d):\n    if a > 0:\n        t = b\n    elif a < 0:\n        t = a // 2\n    else:\n        t = d\n    return t, c, d, a\n");
    for seed in LIMITS {
        let (mut a, mut b, mut c, mut d) = (seed, 2, 3, 4);
        for n in 0..30 {
            assert_eq!(engine.run(seed, n).unwrap(), vec![a, b, c, d]);
            (a, b, c, d) = (
                if a > 0 {
                    b
                } else if a < 0 {
                    a.div_euclid(2)
                } else {
                    d
                },
                c,
                d,
                a,
            );
        }
    }
    engine.release();
    let engine = load(&one(
        "if x > 0:\n    t = 3\nelse:\n    t = x\ny = t * 2\nreturn y,",
    ));
    assert_eq!(engine.run(i64::MAX, 1).unwrap(), vec![6]);
    assert!(engine.run(i64::MIN, 1).is_err());
    engine.release();
}

#[test]
fn exact_endpoint_for_periodic_and_irregular_runs() {
    let engine=load("def initial(seed):\n    return seed, 0, 0\ndef step(x, s, t):\n    x = (x * 48271) % 2147483647\n    s += x % 13 - 6\n    if s < 0:\n        t -= s\n    else:\n        t += s // 7\n    return x, s, t\n");
    for seed in [1, 11, 29, 65535, 73012961] {
        let (mut x, mut s, mut t) = (seed, 0i64, 0i64);
        for n in 0..=1000000 {
            if n <= 10 || n % 32749 == 0 || n == 1000000 {
                assert_eq!(engine.run(seed, n).unwrap(), vec![x, s, t]);
            }
            x = x * 48271 % 2147483647;
            s += x % 13 - 6;
            t += if s < 0 { -s } else { s / 7 };
        }
    }
    engine.release();
}
