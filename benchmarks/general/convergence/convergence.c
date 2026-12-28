/* Bounded exact finite-state evaluation on GIL CPython 3.10+. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdint.h>
#include <string.h>

typedef unsigned char Byte;
#define AT PyTuple_GET_ITEM
#define COUNT PyTuple_GET_SIZE
#define DATA(obj) ((const Byte *)PyBytes_AS_STRING(obj))
#define LENGTH PyBytes_GET_SIZE

/* A checked input retains just the two original immutable objects. */
typedef struct {
    PyObject_HEAD
    PyObject *rows, *histories;
} Ticket;

static void release(Ticket *t) {
    Py_DECREF(t->rows);
    Py_DECREF(t->histories);
    PyObject_Del(t);
}

static PyTypeObject TicketType = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "_convergence.Validated",
    .tp_basicsize = sizeof(Ticket),
    .tp_dealloc = (destructor)release,
    .tp_flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_DISALLOW_INSTANTIATION,
};

static int inside(PyObject *data, int bound) {
    if (bound == 256) return 1;
    const Byte *p = DATA(data);
    Byte invalid = 0;
    for (Py_ssize_t i = 0; i < LENGTH(data); ++i)
        invalid |= (p[i] >= bound);
    return !invalid;
}

static PyObject *validate(PyObject *self, PyObject *args) {
    (void)self;
    PyObject *rows, *histories;
    if (!PyArg_UnpackTuple(args, "validate", 2, 2, &rows, &histories)) return NULL;
    if (!PyTuple_CheckExact(rows) || !PyTuple_CheckExact(histories)) goto type;
    if (COUNT(rows) < 1 || COUNT(rows) > 256 || COUNT(histories) > 128) goto range;
    int a = (int)COUNT(rows);
    PyObject *first = AT(rows, 0);
    if (!PyBytes_CheckExact(first)) goto type;
    if (LENGTH(first) < 1 || LENGTH(first) > 256) goto range;
    int s = (int)LENGTH(first);
    for (int i = 0; i < a; ++i) {
        PyObject *r = AT(rows, i);
        if (!PyBytes_CheckExact(r)) goto type;
        if (LENGTH(r) != s || !inside(r, s)) goto range;
    }
    int remaining = 262144;
    for (Py_ssize_t i = 0; i < COUNT(histories); ++i) {
        PyObject *pair = AT(histories, i);
        if (!PyTuple_CheckExact(pair)) goto type;
        if (COUNT(pair) != 2) goto range;
        PyObject *start = AT(pair, 0), *events = AT(pair, 1);
        if (!PyLong_CheckExact(start) || !PyBytes_CheckExact(events)) goto type;
        int overflow;
        long x = PyLong_AsLongAndOverflow(start, &overflow);
        if (overflow || x < 0 || x >= s || LENGTH(events) > 65536 ||
            LENGTH(events) > remaining || !inside(events, a)) goto range;
        remaining -= (int)LENGTH(events);
    }
    Ticket *t = PyObject_New(Ticket, &TicketType);
    if (!t) return NULL;
    t->rows = Py_NewRef(rows);
    t->histories = Py_NewRef(histories);
    return (PyObject *)t;
type:
    PyErr_SetString(PyExc_TypeError, "need exact tuples, bytes and integer states");
    return NULL;
range:
    PyErr_SetString(PyExc_ValueError, "invalid shape, length, state or event");
    return NULL;
}

enum { DIRECT, RESET, CONVERGE };

typedef struct {
    const Byte *rows[256];
    Byte constant[256], monotone[256]; /* monotone 0 unknown, 1 yes, 2 no */
    int states, resets, last_reset, separate;
} Table;

typedef struct {
    unsigned long forward, reset_span, reset_hits, trials, steps, tested;
    unsigned long layers, mono_hits, map_hits, pauses;
} Stats;

static int flat(const Byte *r, int s) {
    return r[0] == r[s - 1] && !memcmp(r, r + 1, (size_t)(s - 1));
}

static void prepare(Table *t, PyObject *rows, int method) {
    int s = t->states = (int)LENGTH(AT(rows, 0));
    t->resets = t->last_reset = 0;
    t->separate = (s > 1);
    for (int e = 0; e < COUNT(rows); ++e) {
        const Byte *r = t->rows[e] = DATA(AT(rows, e));
        if (method == DIRECT) continue;
        int constant = flat(r, s);
        t->constant[e] = (Byte)constant;
        if (constant) {
            t->resets++;
            t->last_reset = e;
        }
        if (method == CONVERGE) {
            t->monotone[e] = (Byte)constant;
            t->separate &= ((r[0] == 0 && r[s-1] == s-1) ||
                            (r[0] == s-1 && r[s-1] == 0));
        }
    }
}

static Byte forward(const Table *t, Byte x, const Byte *p, int n, Stats *out) {
    if (out) out->forward += n;
    for (int j = 0; j < n; ++j) x = t->rows[p[j]][x];
    return x;
}

/* A single reset code permits scanning eight bytes per negative test. */
static int last(const Table *t, const Byte *p, int n) {
    if (t->resets == 1) {
        uint64_t ones = UINT64_C(0x0101010101010101);
        uint64_t mask = ones * t->last_reset;
        while (n >= 8) {
            uint64_t w;
            memcpy(&w, p + n - 8, sizeof w);
            w ^= mask;
            if ((w - ones) & ~w & (ones << 7)) break;
            n -= 8;
        }
    }
    while (n && !t->constant[p[n-1]]) --n;
    return n; /* zero, or one past the last constant transition */
}

static int search(const Table *t, const Byte *p, int n, Stats *out) {
    int next = last(t, p, n);
    if (out) {
        out->reset_span += n - next + (next != 0);
        out->reset_hits += (next != 0);
    }
    return next;
}

static Byte finish(const Table *t, Byte start, const Byte *p, int n, int end, Stats *out) {
    int j = t->resets && end ? search(t, p, end, out) : 0;
    Byte x = j ? t->rows[p[j-1]][0] : start;
    return forward(t, x, p + j, n - j, out);
}

/* Both nondecreasing and nonincreasing maps preserve a monotone composition. */
static int ordered(Table *t, const Byte *p, int n, Stats *out) {
    for (int j = 0; j < n; ++j) {
        int e = p[j];
        if (!t->monotone[e]) {
            const Byte *r = t->rows[e];
            int bad = 0;
            if (r[0] <= r[t->states-1]) {
                for (int i = 1; i < t->states; ++i) bad |= r[i-1] > r[i];
            } else {
                for (int i = 1; i < t->states; ++i) bad |= r[i-1] < r[i];
            }
            t->monotone[e] = (Byte)(1 + bad);
            if (out) out->tested++;
        }
        if (t->monotone[e] == 2) return 0;
    }
    return 1;
}

/* Test all possible inputs of a suffix, stopping once its map is constant. */
static int common(const Table *t, const Byte *p, int n, Stats *out) {
    Byte scratch[2][256];
    const Byte *f = t->rows[p[n-1]];
    int s = t->states;
    for (int j = n - 2; j >= 0; --j) {
        Byte *next = scratch[j & 1];
        const Byte *r = t->rows[p[j]];
        for (int i = 0; i < s; ++i) next[i] = f[r[i]];
        if (out) out->layers++;
        if (flat(next, s)) return next[0];
        f = next;
    }
    return -1;
}

/* Endpoint agreement only proposes a certificate. A check must still prove it. */
static int certify(Table *t, const Byte *p, int n, Stats *out) {
    int bound = n / 4;
    if (bound > 1024) bound = 1024;
    int budget = 2 * n; /* upper bound on complete map cells composed */
    for (int k = 8; ; ) {
        const Byte *q = p + n - k;
        Byte a = 0, b = (Byte)(t->states - 1);
        for (int j = 0; j < k; ++j) {
            const Byte *r = t->rows[q[j]];
            a = r[a];
            b = r[b];
        }
        if (out) {
            out->trials++;
            out->steps += k;
        }
        if (a == b) {
            if (ordered(t, q, k, out)) {
                if (out) out->mono_hits++;
                return a;
            }
            int cells = k * t->states;
            if (cells > budget) break;
            budget -= cells;
            int x = common(t, q, k, out);
            if (x >= 0) {
                if (out) out->map_hits++;
                return x;
            }
            /* Every longer suffix contains this same nonmonotone transition. */
            if (bound > budget / t->states) bound = budget / t->states;
        }
        if (k >= bound) break;
        int next = 4 * k;
        int affordable = budget / t->states;
        if (k < affordable && affordable < next) next = affordable;
        k = next < bound ? next : bound;
    }
    return -1;
}

static Byte converge(Table *t, Byte start, const Byte *p, int n,
                     int *miss, int *pause, Stats *out) {
    if (t->separate) return forward(t, start, p, n, out);
    if (n < 32) return finish(t, start, p, n, n, out);
    if (*pause) {
        --*pause;
        if (out) out->pauses++;
        return finish(t, start, p, n, n, out);
    }
    int end = n;
    if (t->resets) {
        end -= 32;
        int j = search(t, p + end, 32, out);
        if (j) {
            *miss = 0;
            return forward(t, t->rows[p[end+j-1]][0], p + end + j, 32 - j, out);
        }
    }
    int x = certify(t, p, n, out);
    if (x >= 0) {
        *miss = 0;
        return (Byte)x;
    }
    if (++*miss == 2) {
        *pause = 6;
        *miss = 0;
    }
    return finish(t, start, p, n, end, out);
}

static PyObject *run(PyObject *arg, int method, Stats *out) {
    if (Py_TYPE(arg) != &TicketType) {
        PyErr_SetString(PyExc_TypeError, "expected the result of validate(table, histories)");
        return NULL;
    }
    Ticket *token = (Ticket *)arg;
    PyObject *histories = token->histories;
    Table table;
    prepare(&table, token->rows, method);
    PyObject *result = PyTuple_New(COUNT(histories));
    if (!result) return NULL;
    int miss = 0, pause = 0;
    for (Py_ssize_t i = 0; i < COUNT(histories); ++i) {
        PyObject *pair = AT(histories, i);
        Byte x = (Byte)PyLong_AsLong(AT(pair, 0));
        const Byte *p = DATA(AT(pair, 1));
        int n = (int)LENGTH(AT(pair, 1));
        if (method == DIRECT) x = forward(&table, x, p, n, out);
        else if (method == RESET) x = finish(&table, x, p, n, n, out);
        else x = converge(&table, x, p, n, &miss, &pause, out);
        PyObject *item = PyLong_FromLong(x);
        if (!item) {
            Py_DECREF(result);
            return NULL;
        }
        PyTuple_SET_ITEM(result, i, item);
    }
    return result;
}

static PyObject *direct(PyObject *self, PyObject *t) {
    (void)self;
    return run(t, DIRECT, NULL);
}

static PyObject *reset(PyObject *self, PyObject *t) {
    (void)self;
    return run(t, RESET, NULL);
}

static PyObject *solve(PyObject *self, PyObject *t) {
    (void)self;
    return run(t, CONVERGE, NULL);
}

static PyObject *account(PyObject *self, PyObject *args) {
    (void)self;
    PyObject *ticket;
    int method;
    if (!PyArg_ParseTuple(args, "Oi", &ticket, &method)) return NULL;
    if (method < DIRECT || method > CONVERGE) {
        PyErr_SetString(PyExc_ValueError, "method must be 0, 1 or 2");
        return NULL;
    }
    Stats c = {0};
    PyObject *states = run(ticket, method, &c);
    if (!states) return NULL;
    return Py_BuildValue("(N{s:k,s:k,s:k,s:k,s:k,s:k,s:k,s:k,s:k,s:k})", states,
                         "forward", c.forward, "reset_span", c.reset_span,
                         "reset_hits", c.reset_hits, "trials", c.trials,
                         "steps", c.steps, "tested", c.tested, "layers", c.layers,
                         "mono_hits", c.mono_hits, "map_hits", c.map_hits, "pauses", c.pauses);
}

static PyMethodDef methods[] = {
    {"validate", validate, METH_VARARGS, "Validate and retain the unmodified input pair."},
    {"direct", direct, METH_O, "Apply every event in order."},
    {"reset", reset, METH_O, "Start after the last constant transition."},
    {"converge", solve, METH_O, "Certify convergence with an exact fallback."},
    {"account", account, METH_VARARGS, "Return states and work counters for method 0, 1 or 2."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "_convergence",
    .m_size = -1,
    .m_methods = methods,
};

PyMODINIT_FUNC PyInit__convergence(void) {
    if (PyType_Ready(&TicketType) < 0) return NULL;
    return PyModule_Create(&module);
}
