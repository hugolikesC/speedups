// rustc --edition=2021 --test proof_test.rs -o proof_test
mod proof;
#[path = "../reader.rs"]
mod reader;

use proof::certify;
use reader::{read_rules, Rule};

fn rule(params: &str, body: &str) -> Rule {
    let zeros = vec!["0"; params.split(',').count()].join(",");
    let text = format!(
        "def initial(seed):\n    return ({zeros},)\ndef step({params}):\n    {}\n",
        body.replace('\n', "\n    ")
    );
    read_rules(&text).unwrap().step
}

// Independent concrete transitions generate observations, then check every
// actual tick to the claimed endpoint. No proof arithmetic is reused.
fn check<F: Fn(&mut [i64])>(
    rule: &Rule,
    mut state: Vec<i64>,
    period: usize,
    limit: usize,
    tick: F,
) -> usize {
    let mut samples = vec![state.clone()];
    for _ in 0..5 {
        for _ in 0..period {
            tick(&mut state);
        }
        samples.push(state.clone());
    }
    let (predicted, b) = certify(rule, &samples, period, limit).expect("expected proof");
    assert!((1..=limit).contains(&b));
    for _ in 0..period * b {
        tick(&mut state);
    }
    assert_eq!(predicted, state);
    b
}

fn sequence(start: i64, delta: i64) -> Vec<Vec<i64>> {
    (0..6).map(|j| vec![start + delta * j]).collect()
}

#[test]
fn finite_differences_and_products() {
    let drift = rule("x,v,a,j", "x += v\nv += a\na += j\nj += 2\nreturn x,v,a,j");
    let product = rule("i,sq,fourth", "i += 1\nsq = i*i\nreturn i,sq,sq*sq");
    let cubic = rule("x, y", "x += 1\nreturn x, x*x*x");
    for period in [1, 2, 3, 16] {
        assert_eq!(
            check(&drift, vec![11, -2, 3, -4], period, 100, |s| {
                s[0] += s[1];
                s[1] += s[2];
                s[2] += s[3];
                s[3] += 2;
            }),
            100
        );
        assert_eq!(
            check(&product, vec![-8, 64, 4096], period, 100, |s| {
                s[0] += 1;
                s[1] = s[0].pow(2);
                s[2] = s[0].pow(4);
            }),
            100
        );
        assert_eq!(
            check(&cubic, vec![0, 0], period, 100, |s| {
                s[0] += 1;
                s[1] = s[0].pow(3);
            }),
            100
        );
    }
}

#[test]
fn phases_branches_and_simultaneous_returns() {
    let r=rule("a,b,phase", "if phase == 0:\n    d = 3\nelif phase == 1:\n    d = 1\nelse:\n    d = -2\nreturn b+d, a+d, (phase+1)%3");
    for phase in 0..3 {
        assert_eq!(
            check(&r, vec![3, 21, phase], 6, 103, |s| {
                let d = [3, 1, -2][s[2] as usize];
                s.swap(0, 1);
                s[0] += d;
                s[1] += d;
                s[2] = (s[2] + 1) % 3;
            }),
            103
        );
    }
}

#[test]
fn full_interval_guards_and_lazy_evaluation() {
    let interior = rule(
        "x",
        "if (x-9)*(x-17) <= 0:\n    x += 10\nelse:\n    x += 1\nreturn x,",
    );
    let b = check(&interior, vec![0], 1, 80, |s| {
        s[0] += if (9..=17).contains(&s[0]) { 10 } else { 1 }
    });
    assert!(b <= 4);
    let lazy=rule("x","if x >= 0 or 1//0:\n    d = 4 if not (x < 0 and 1//0) else 1//0\nelse:\n    d = 1//0\nreturn x+d,");
    assert_eq!(check(&lazy, vec![0], 1, 300, |s| s[0] += 4), 300);
    let event = rule("x", "return x + (1 if x != 11 else 50),");
    assert_eq!(
        check(&event, vec![0], 1, 100, |s| s[0] +=
            if s[0] == 11 { 50 } else { 1 }),
        6
    );
    let neg = rule("x", "return x + 1 if x < 0 else 0,");
    assert_eq!(
        check(&neg, vec![-20], 3, 100, |s| s[0] = 0.min(s[0] + 1)),
        1
    );
}

#[test]
fn signed_floor_and_remainder() {
    let rule1 = rule("x,q,r,d", "x += 1\nreturn x,x//d,x%d,d");
    for d in [-9i64, -2, -1, 1, 2, 9] {
        let sign = d.signum();
        for start in [-151i64, -13, 0, 51] {
            let oracle = |n: i64| {
                (
                    (n * sign).div_euclid(d.abs()),
                    sign * (n * sign).rem_euclid(d.abs()),
                )
            };
            let (q, r) = oracle(start);
            assert_eq!(
                check(
                    &rule1,
                    vec![start, q, r, d],
                    d.unsigned_abs() as usize,
                    91,
                    |s| {
                        s[0] += 1;
                        (s[1], s[2]) = oracle(s[0]);
                    }
                ),
                91
            );
        }
    }
    let dynamic = rule("x", "z = x-12\nreturn x + z//z,");
    assert_eq!(
        check(&dynamic, vec![0], 1, 50, |s| {
            assert_ne!(s[0], 12);
            s[0] += 1
        }),
        7
    );
    let exact = rule("x", "return x + x % -1,");
    assert_eq!(
        certify(&exact, &sequence(i64::MIN, 0), 1, 30),
        Some((vec![i64::MIN], 30))
    );
}

#[test]
fn never_hide_arithmetic_failure() {
    let plus = rule("x", "return x + 1,");
    assert_eq!(
        certify(&plus, &sequence(i64::MAX - 8, 1), 1, 30),
        Some((vec![i64::MAX], 3))
    );
    let check_only = rule("x", "unused = x * 2\nreturn x + 1,");
    let hi = i64::MAX / 2;
    assert_eq!(
        certify(&check_only, &sequence(hi - 8, 1), 1, 30),
        Some((vec![hi + 1], 4))
    );
    let cancellation = rule("x", "return (x + 2) - 1,");
    assert_eq!(
        certify(&cancellation, &sequence(i64::MAX - 6, 1), 1, 10),
        None
    );
    for term in ["x // -1", "-x", "0-x"] {
        let r = rule("x", &format!("unused = {term}\nreturn x - 1,"));
        assert_eq!(certify(&r, &sequence(i64::MIN + 5, -1), 1, 10), None);
    }
    let literal = rule("x", "return x if x > -9223372036854775808 else 0,");
    assert_eq!(
        certify(&literal, &sequence(i64::MAX, 0), 1, 12),
        Some((vec![i64::MAX], 12))
    );
}

#[test]
fn no_extrapolation_from_samples_alone() {
    let seq = sequence(0, 1);
    let changed = rule("x", "return x + (1 if x < 5 else 2),");
    assert_eq!(certify(&changed, &seq, 1, 50), None);
    let disguised = rule(
        "x",
        "y = 0\nif x >= 5:\n    y = (x-5)*(x-6)*(x-7)*(x-8)*(x-9)\nreturn x+1+y,",
    );
    assert_eq!(certify(&disguised, &seq, 1, 50), None);
    let linear = rule("x", "return x+1,");
    assert_eq!(certify(&linear, &seq, 2, 50), None);
    assert_eq!(certify(&linear, &seq[..5], 1, 50), None);
    assert_eq!(certify(&linear, &seq, 1, 0), None);
    assert_eq!(certify(&linear, &seq, 0, 50), None);
    assert_eq!(certify(&linear, &seq, usize::MAX, 50), None);
    let mut changed_history = seq.clone();
    changed_history[1][0] += 1;
    assert_eq!(certify(&linear, &changed_history, 1, 50), None);
    changed_history[1].clear();
    assert_eq!(certify(&linear, &changed_history, 1, 50), None);
    let fixed = rule("x", "return x,");
    assert_eq!(
        certify(&fixed, &sequence(3, 0), 2, usize::MAX),
        Some((vec![3], usize::MAX / 2))
    );
}

#[test]
fn lines_are_still_required_to_close() {
    use proof::certify_line;
    let r = rule("x,y", "return (x + 1) % 3, y + 2");
    let obs = vec![vec![1, -100], vec![1, -94], vec![1, -88]];
    let (finish, b) = certify_line(&r, &obs, 3, 1_000_000).unwrap();
    assert_eq!(b, 1_000_000);
    assert_eq!(finish, vec![1, 5_999_912]);
    assert!(certify_line(&r, &obs, 4, 10).is_none());
    assert!(certify_line(&r, &obs[1..], 3, 10).is_none());
    let wrong = vec![vec![1, -100], vec![1, -97], vec![1, -94]];
    assert!(certify_line(&r, &wrong, 3, 100).is_none());
    let guard = rule("x", "if x == 17:\n    x = 0\nelse:\n    x += 1\nreturn x,");
    let (v, b) = certify_line(&guard, &[vec![2], vec![3], vec![4]], 1, 10_000).unwrap();
    assert_eq!((v, b), (vec![17], 13));
    let max = rule("x", "return x + 2,");
    let (v, b) = certify_line(
        &max,
        &[vec![i64::MAX - 10], vec![i64::MAX - 8], vec![i64::MAX - 6]],
        1,
        8000,
    )
    .unwrap();
    assert_eq!((v, b), (vec![i64::MAX], 3));
}
