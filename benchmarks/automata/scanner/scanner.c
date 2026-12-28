/* Deterministic byte walks, checked GIL CPython API. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdint.h>

#if PY_VERSION_HEX < 0x030A0000 || defined(Py_GIL_DISABLED)
#error "Use GIL-enabled CPython 3.10 or later"
#endif

enum { MAX_STATES = 16, ALPHABET = 256, SPAN = 65536 };
#define CAPSULE "_bytewalk.table"
#define BIAS INT64_C(2147483648)
#define METHOD(f) ((PyCFunction)(void (*)(void))(f))

typedef struct {
    unsigned count;
    int permutations;
    /* Byte-major. Upper half is destination, lower half is biased cost. */
    uint64_t edge[];
} Machine;

typedef struct {
    int64_t total;
    unsigned q;
} Path;

static int
check_tuple(PyObject *obj, Py_ssize_t n)
{
    if (!PyTuple_CheckExact(obj)) {
        PyErr_SetString(PyExc_TypeError, "expected a plain tuple");
        return -1;
    }
    if (PyTuple_GET_SIZE(obj) != n) {
        PyErr_SetString(PyExc_ValueError, "wrong tuple length");
        return -1;
    }
    return 0;
}

static int
read_state(PyObject *obj, unsigned count)
{
    if (!PyLong_CheckExact(obj)) {
        PyErr_SetString(PyExc_TypeError, "states must be plain integers");
        return -1;
    }
    int outside;
    long q = PyLong_AsLongAndOverflow(obj, &outside);
    if (q == -1 && PyErr_Occurred()) return -1;
    if (outside || q < 0 || (unsigned long)q >= count) {
        PyErr_SetString(PyExc_ValueError, "state outside the table");
        return -1;
    }
    return (int)q;
}

static int
read_cost(PyObject *obj, int64_t *dest)
{
    if (!PyLong_CheckExact(obj)) {
        PyErr_SetString(PyExc_TypeError, "scores must be plain integers");
        return -1;
    }
    long long value = PyLong_AsLongLong(obj);
    if (value == -1 && PyErr_Occurred()) return -1;
    *dest = (int64_t)value;
    return 0;
}

static int
fill(Machine *m, PyObject *transitions, PyObject *costs)
{
    unsigned seen[ALPHABET] = {0};
    m->permutations = 1;
    for (unsigned q = 0; q < m->count; ++q) {
        PyObject *dest = PyTuple_GET_ITEM(transitions, q);
        PyObject *weights = PyTuple_GET_ITEM(costs, q);
        if (check_tuple(dest, ALPHABET) || check_tuple(weights, ALPHABET)) return -1;
        for (unsigned b = 0; b < ALPHABET; ++b) {
            int end = read_state(PyTuple_GET_ITEM(dest, b), m->count);
            int64_t cost;
            if (end < 0 || read_cost(PyTuple_GET_ITEM(weights, b), &cost)) return -1;
            if (cost < INT32_MIN || cost > INT32_MAX) {
                PyErr_SetString(PyExc_OverflowError, "score out of range");
                return -1;
            }
            if (seen[b] & (1u << end)) m->permutations = 0;
            seen[b] |= 1u << end;
            m->edge[b * m->count + q] = ((uint64_t)end << 32) | (uint64_t)(cost + BIAS);
        }
    }
    return 0;
}

static inline int64_t
score(uint64_t edge)
{
    return (int64_t)(uint32_t)edge - BIAS;
}

/* Direct scans have one dependency chain and no summary bookkeeping. */
static inline void
one(const Machine *m, Path *out, const unsigned char *data, size_t n)
{
    unsigned q = out->q;
    int64_t total = out->total;
    for (size_t i = 0; i < n; ++i) {
        uint64_t e = m->edge[data[i] * m->count + q];
        q = (unsigned)(e >> 32);
        total += score(e);
    }
    out->q = q;
    out->total = total;
}

/* Constant inner widths let the compiler interleave independent walks.
   There is no per-byte dispatch or assumption about vector instructions. */
static void
many(const Machine *restrict m, Path *restrict out, unsigned k,
     const unsigned char *restrict data, size_t n)
{
#define WALK(W) case W: {                                                   \
    for (size_t i = 0; i < n; ++i) {                                       \
        const uint64_t *row = m->edge + data[i] * m->count;                 \
        for (unsigned j = 0; j < (W); ++j) {                               \
            uint64_t e = row[out[j].q];                                     \
            out[j].q = (unsigned)(e >> 32);                                \
            out[j].total += score(e);                                       \
        }                                                                   \
    }                                                                       \
    break;                                                                  \
}
    switch (k) {
        case 1: one(m, out, data, n); break;
        WALK(2)  WALK(3)  WALK(4)  WALK(5)  WALK(6)
        WALK(7)  WALK(8)  WALK(9)  WALK(10) WALK(11)
        WALK(12) WALK(13) WALK(14) WALK(15) WALK(16)
    }
#undef WALK
}

static void
part(const Machine *m, Path *out, unsigned count, const unsigned char *data, size_t n)
{
    if (count == 1) {
        one(m, out, data, n);
        return;
    }
    if (m->permutations || n <= 8) {
        many(m, out, count, data, n);
        return;
    }
    many(m, out, count, data, 8);
    size_t pos = 8;
    size_t span = 64;
    while (pos < n) {
        /* One future per distinct current endpoint. Preserve every prefix cost. */
        unsigned char seen[MAX_STATES] = {0};
        unsigned char group[MAX_STATES];
        Path suffix[MAX_STATES];
        unsigned k = 0;
        for (unsigned i = 0; i < count; ++i) {
            unsigned q = out[i].q;
            if (!seen[q]) {
                suffix[k].q = q;
                suffix[k].total = 0;
                seen[q] = (unsigned char)++k;
            }
            group[i] = (unsigned char)(seen[q] - 1);
        }
        size_t length = (k == 1 || n - pos < span) ? n - pos : span;
        many(m, suffix, k, data + pos, length);
        for (unsigned i = 0; i < count; ++i) {
            const Path *extra = &suffix[group[i]];
            out[i].q = extra->q;
            out[i].total += extra->total;
        }
        pos += length;
        span = 512;
    }
}

/* No Python API calls in part(). Keep explicit owners while releasing the GIL.
   A complete scan is at most 2**32 bytes, so all prefix totals fit int64_t. */
static int
walk(PyObject *owner, const Machine *m, PyObject *data, Path *out, unsigned count)
{
    if (!PyBytes_CheckExact(data)) {
        PyErr_SetString(PyExc_TypeError, "data must be plain bytes");
        return -1;
    }
    size_t n = (size_t)PyBytes_GET_SIZE(data);
    if (n > (UINT64_C(1) << 32)) {
        PyErr_SetString(PyExc_OverflowError, "input exceeds 2**32 bytes");
        return -1;
    }
    const unsigned char *p = (const unsigned char *)PyBytes_AS_STRING(data);
    if (n >= SPAN) {
        Py_INCREF(owner);
        Py_INCREF(data);
        do {
            Py_BEGIN_ALLOW_THREADS
            part(m, out, count, p, SPAN);
            Py_END_ALLOW_THREADS
            p += SPAN;
            n -= SPAN;
            if (PyErr_CheckSignals() < 0) {
                Py_DECREF(data);
                Py_DECREF(owner);
                return -1;
            }
        } while (n >= SPAN);
        if (n) part(m, out, count, p, n);
        Py_DECREF(data);
        Py_DECREF(owner);
    } else if (n) {
        part(m, out, count, p, n);
    }
    return 0;
}

static PyObject *
pair(Path p)
{
    PyObject *q = PyLong_FromLong((long)p.q);
    if (!q) return NULL;
    PyObject *total = PyLong_FromLongLong((long long)p.total);
    if (!total) { Py_DECREF(q); return NULL; }
    PyObject *result = PyTuple_New(2);
    if (!result) { Py_DECREF(q); Py_DECREF(total); return NULL; }
    PyTuple_SET_ITEM(result, 0, q);
    PyTuple_SET_ITEM(result, 1, total);
    return result;
}

static PyObject *
summary(const Path *out, unsigned n)
{
    PyObject *result = PyTuple_New(n);
    if (!result) return NULL;
    for (unsigned i = 0; i < n; ++i) {
        PyObject *entry = pair(out[i]);
        if (!entry) { Py_DECREF(result); return NULL; }
        PyTuple_SET_ITEM(result, i, entry);
    }
    return result;
}

static int
unpack_summary(PyObject *obj, unsigned count, Path *out)
{
    if (check_tuple(obj, count)) return -1;
    for (unsigned i = 0; i < count; ++i) {
        PyObject *entry = PyTuple_GET_ITEM(obj, i);
        if (check_tuple(entry, 2)) return -1;
        int q = read_state(PyTuple_GET_ITEM(entry, 0), count);
        if (q < 0 || read_cost(PyTuple_GET_ITEM(entry, 1), &out[i].total)) return -1;
        out[i].q = (unsigned)q;
    }
    return 0;
}

/* Bind up to two parameters without allocating an argument tuple on hot calls. */
static int
bind_args(PyObject *const *args, Py_ssize_t n, PyObject *keys, const char *first,
          const char *second, int required, PyObject **parsed)
{
    if (n > (second ? 2 : 1)) goto invalid;
    parsed[0] = n ? args[0] : NULL;
    parsed[1] = n == 2 ? args[1] : NULL;
    if (keys) {
        for (Py_ssize_t i = 0; i < PyTuple_GET_SIZE(keys); ++i) {
            PyObject *name = PyTuple_GET_ITEM(keys, i);
            int k;
            if (!PyUnicode_Check(name)) goto invalid;
            if (PyUnicode_CompareWithASCIIString(name, first) == 0) k = 0;
            else if (second && PyUnicode_CompareWithASCIIString(name, second) == 0) k = 1;
            else goto invalid;
            if (parsed[k]) goto invalid;
            parsed[k] = args[n + i];
        }
    }
    if (!parsed[0] || (required == 2 && !parsed[1])) goto invalid;
    return 0;
invalid:
    PyErr_SetString(PyExc_TypeError, "invalid scanner arguments");
    return -1;
}

static PyObject *
direct(PyObject *self, PyObject *const *args, Py_ssize_t n, PyObject *keys)
{
    PyObject *a[2];
    if (bind_args(args, n, keys, "data", "initial_state", 1, a)) return NULL;
    Machine *m = PyCapsule_GetPointer(self, CAPSULE);
    if (!m) return NULL;
    int q = a[1] ? read_state(a[1], m->count) : 0;
    if (q < 0) return NULL;
    Path result = {0, (unsigned)q};
    if (walk(self, m, a[0], &result, 1)) return NULL;
    return pair(result);
}

static PyObject *
scan(PyObject *self, PyObject *const *args, Py_ssize_t n, PyObject *keys)
{
    PyObject *a[2];
    if (bind_args(args, n, keys, "data", NULL, 1, a)) return NULL;
    Machine *m = PyCapsule_GetPointer(self, CAPSULE);
    if (!m) return NULL;
    Path out[MAX_STATES];
    const unsigned count = m->count;
    for (unsigned i = 0; i < count; ++i) {
        out[i].q = i;
        out[i].total = 0;
    }
    if (walk(self, m, a[0], out, count)) return NULL;
    return summary(out, count);
}

static PyObject *
merge(PyObject *self, PyObject *const *args, Py_ssize_t n, PyObject *keys)
{
    PyObject *a[2];
    if (bind_args(args, n, keys, "left", "right", 2, a)) return NULL;
    Machine *m = PyCapsule_GetPointer(self, CAPSULE);
    if (!m) return NULL;
    Path left[MAX_STATES], right[MAX_STATES];
    if (unpack_summary(a[0], m->count, left) ||
        unpack_summary(a[1], m->count, right)) return NULL;
    for (unsigned i = 0; i < m->count; ++i) {
        Path extra = right[left[i].q];
        if ((extra.total > 0 && left[i].total > INT64_MAX - extra.total) ||
            (extra.total < 0 && left[i].total < INT64_MIN - extra.total)) {
            PyErr_SetString(PyExc_OverflowError, "composed score out of range");
            return NULL;
        }
        left[i].q = extra.q;
        left[i].total += extra.total;
    }
    return summary(left, m->count);
}

static void
destroy(PyObject *self)
{
    PyMem_Free(PyCapsule_GetPointer(self, CAPSULE));
}

static PyMethodDef operations[] = {
    {"scan", METHOD(scan), METH_FASTCALL | METH_KEYWORDS, "Summarize all initial states."},
    {"merge", METHOD(merge), METH_FASTCALL | METH_KEYWORDS, "Compose summaries in stream order."},
    {"direct", METHOD(direct), METH_FASTCALL | METH_KEYWORDS, "Walk from one initial state."}
};

static PyObject *
compile_scanner(PyObject *self, PyObject *args, PyObject *kwargs)
{
    (void)self;
    static char *names[] = {"transitions", "costs", NULL};
    PyObject *transitions, *costs;
    if (!PyArg_ParseTupleAndKeywords(args, kwargs, "OO:compile_scanner", names,
                                     &transitions, &costs)) return NULL;
    if (!PyTuple_CheckExact(transitions)) {
        PyErr_SetString(PyExc_TypeError, "expected a plain tuple");
        return NULL;
    }
    Py_ssize_t n = PyTuple_GET_SIZE(transitions);
    if (n < 1 || n > MAX_STATES) {
        PyErr_SetString(PyExc_ValueError, "expected 1 to 16 states");
        return NULL;
    }
    if (check_tuple(costs, n)) return NULL;
    Machine *m = PyMem_Malloc(sizeof(*m) + (size_t)n * ALPHABET * sizeof(uint64_t));
    if (!m) return PyErr_NoMemory();
    m->count = (unsigned)n;
    if (fill(m, transitions, costs)) {
        PyMem_Free(m);
        return NULL;
    }
    PyObject *owner = PyCapsule_New(m, CAPSULE, destroy);
    if (!owner) { PyMem_Free(m); return NULL; }
    PyObject *functions = PyTuple_New(3);
    if (!functions) { Py_DECREF(owner); return NULL; }
    for (unsigned i = 0; i < 3; ++i) {
        PyObject *fn = PyCFunction_NewEx(&operations[i], owner, NULL);
        if (!fn) {
            Py_DECREF(functions);
            Py_DECREF(owner);
            return NULL;
        }
        PyTuple_SET_ITEM(functions, i, fn);
    }
    Py_DECREF(owner);
    return functions;
}

static PyMethodDef methods[] = {
    {"compile_scanner", METHOD(compile_scanner), METH_VARARGS | METH_KEYWORDS,
     "Compile two checked tuple tables into (scan, merge, direct)."},
    {NULL, NULL, 0, NULL}
};

static PyModuleDef_Slot slots[] = {{0, NULL}};
static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT, "_bytewalk", NULL, 0, methods, slots, NULL, NULL, NULL
};

PyMODINIT_FUNC
PyInit__bytewalk(void)
{
    return PyModuleDef_Init(&module);
}
