/* Exact edit bounds, C11 and the public full CPython API. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdint.h>
#include <limits.h>
#include <string.h>

typedef struct {
    const unsigned char *data;
    size_t length, width;
} Text;

static int text(PyObject *obj, Text *t) {
    if (PyBytes_CheckExact(obj)) {
        t->data = (const unsigned char *)PyBytes_AS_STRING(obj);
        t->length = (size_t)PyBytes_GET_SIZE(obj);
        t->width = 1;
    } else if (PyUnicode_CheckExact(obj)) {
#if PY_VERSION_HEX < 0x030C0000
        if (PyUnicode_READY(obj) < 0) return -1;
#endif
        t->data = (const unsigned char *)PyUnicode_DATA(obj);
        t->length = (size_t)PyUnicode_GET_LENGTH(obj);
        t->width = (size_t)PyUnicode_KIND(obj);
        if ((t->width != 1 && t->width != 2 && t->width != 4) ||
            t->length > SIZE_MAX / t->width) {
            PyErr_SetString(PyExc_OverflowError, "unsupported Unicode storage");
            return -1;
        }
    } else {
        PyErr_SetString(PyExc_TypeError, "expected two plain bytes or two plain str objects");
        return -1;
    }
    return 0;
}

/* Use optimized libc comparisons on nonoverlapping spans. Narrow only the
   final failed span. All pointers delimit actual storage, even in reverse. */
static inline size_t byte_run(const unsigned char *x, const unsigned char *y,
                              size_t n, int back) {
    if (x == y || n == 0) return n;
    size_t edge = back ? n - 1 : 0;
    if (x[edge] != y[edge]) return 0;
    size_t done = 0, width = 64;
    while (done < n) {
        size_t k = width < n - done ? width : n - done;
        size_t start = back ? n - done - k : done;
        if (memcmp(x + start, y + start, k) == 0) {
            done += k;
            if (width < 4096) width *= 4;
            continue;
        }
        while (k > 16) {
            size_t half = k / 2;
            start = back ? n - done - half : done;
            if (memcmp(x + start, y + start, half) == 0) {
                done += half;
                k -= half;
            } else {
                k = half;
            }
        }
        for (size_t j = 0; j < k; ++j) {
            size_t i = back ? n - done - 1 : done;
            if (x[i] != y[i]) return done;
            ++done;
        }
        /* Reaching this point requires input mutation during the comparison. */
        return done;
    }
    return done;
}

/* Different Unicode widths. A fixed-size OR reduction lets a compiler
   widen and compare many code points together. No encoding or allocation. */
#define MIXED(NAME, SMALL, LARGE)                                             \
static inline size_t NAME(const SMALL *x, const LARGE *y, size_t n, int back) {\
    size_t done = 0;                                                          \
    while (n - done >= 32) {                                                  \
        size_t start = back ? n - done - 32 : done;                          \
        uint32_t different = 0;                                               \
        for (size_t j = 0; j < 32; ++j)                                     \
            different |= (uint32_t)x[start + j] ^ (uint32_t)y[start + j];   \
        if (different) break;                                                 \
        done += 32;                                                           \
    }                                                                         \
    while (done < n) {                                                        \
        size_t i = back ? n - done - 1 : done;                               \
        if (x[i] != y[i]) break;                                              \
        ++done;                                                               \
    }                                                                         \
    return done;                                                              \
}

MIXED(run12, Py_UCS1, Py_UCS2)
MIXED(run14, Py_UCS1, Py_UCS4)
MIXED(run24, Py_UCS2, Py_UCS4)

static inline size_t common(const Text *x, const Text *y, size_t i, size_t j,
                            size_t n, int back) {
    if (!n) return 0;
    const unsigned char *a = x->data + i * x->width;
    const unsigned char *b = y->data + j * y->width;
    size_t s = x->width, t = y->width;
    if (s == t) return byte_run(a, b, n * s, back) / s;
    if (s > t) {
        const unsigned char *tmp = a;
        a = b;
        b = tmp;
        s = y->width;
        t = x->width;
    }
    if (t == 2) return run12((const Py_UCS1 *)a, (const Py_UCS2 *)b, n, back);
    if (s == 1) return run14((const Py_UCS1 *)a, (const Py_UCS4 *)b, n, back);
    return run24((const Py_UCS2 *)a, (const Py_UCS4 *)b, n, back);
}

static PyObject *answer(size_t a, size_t b, size_t p, size_t q) {
    const size_t indices[] = {a, b, p, q};
    PyObject *out = PyTuple_New(4);
    if (!out) return NULL;
    for (int i = 0; i < 4; ++i) {
        PyObject *v;
        if (i >= 2 && indices[i] == indices[i - 2])
            v = Py_NewRef(PyTuple_GET_ITEM(out, i - 2));
        else
            v = PyLong_FromSize_t(indices[i]);
        if (!v) {
            Py_DECREF(out);
            return NULL;
        }
        PyTuple_SET_ITEM(out, i, v);
    }
    return out;
}

static PyObject *compare(PyObject *const *args, Py_ssize_t argc, int blocks) {
    if (argc != 2 && argc != 6) {
        PyErr_SetString(PyExc_TypeError, "expected two objects or two objects and four offsets");
        return NULL;
    }
    if (Py_TYPE(args[0]) != Py_TYPE(args[1])) {
        PyErr_SetString(PyExc_TypeError, "expected matching types");
        return NULL;
    }
    Text x, y;
    if (text(args[0], &x) < 0 || text(args[1], &y) < 0) return NULL;
    size_t a = 0, b = x.length, p = 0, q = y.length;
    if (argc == 6) {
        for (int i = 2; i < 6; ++i) {
            if (!PyLong_CheckExact(args[i])) {
                PyErr_SetString(PyExc_TypeError, "plain integer offsets required");
                return NULL;
            }
        }
        size_t v[4];
        for (int i = 0; i < 4; ++i) {
            Py_ssize_t index = PyLong_AsSsize_t(args[i + 2]);
            if (index < 0) {
                if (PyErr_Occurred()) PyErr_Clear();
                PyErr_SetString(PyExc_ValueError, "invalid half-open window");
                return NULL;
            }
            v[i] = (size_t)index;
        }
        a = v[0]; b = v[1]; p = v[2]; q = v[3];
        if (a > b || b > x.length || p > q || q > y.length) {
            PyErr_SetString(PyExc_ValueError, "invalid half-open window");
            return NULL;
        }
    }
    size_t span = b - a < q - p ? b - a : q - p;
    if (blocks) span -= span % 32;
    size_t head = common(&x, &y, a, p, span, 0);
    size_t tail = 0;
    if (head != span && !blocks) {
        size_t limit = span - head - (b - a == q - p);
        tail = common(&x, &y, b - limit, q - limit, limit, 1);
    } else if (head != span) {
        /* The historical controller awards each power of two first to the
           left, then to the right. A larger suffix may preempt a shorter
           prefix on repeated text. Equal leading bits of span and head
           force those high-order prefix awards, limiting suffix work. */
        size_t limit;
        if (b - a == q - p) {
            limit = b - a - head - 1;
            limit -= limit % 32;
        } else {
            size_t bits = span ^ head;
            for (size_t shift = 1; shift < sizeof(size_t) * CHAR_BIT; shift *= 2)
                bits |= bits >> shift;
            limit = span & bits;
        }
        head -= head % 32;
        tail = common(&x, &y, b - limit, q - limit, limit, 1);
        tail -= tail % 32;
        if (tail > span - head) {
            size_t room = span, l = 0, r = 0, step = 32;
            while (step <= span / 2) step *= 2;
            for (; step >= 32; step /= 2) {
                if (step <= room && step <= head - l) {
                    l += step;
                    room -= step;
                }
                if (step <= room && step <= tail - r) {
                    r += step;
                    room -= step;
                }
            }
            head = l;
            tail = r;
        }
    }
    return answer(a + head, b - tail, p + head, q - tail);
}

static PyObject *bounds(PyObject *self, PyObject *const *args, Py_ssize_t argc) {
    (void)self;
    return compare(args, argc, 0);
}
static PyObject *peel(PyObject *self, PyObject *const *args, Py_ssize_t argc) {
    (void)self;
    return compare(args, argc, 1);
}

static PyMethodDef methods[] = {
    {"bounds", (PyCFunction)(void (*)(void))bounds, METH_FASTCALL,
     "Maximal equal prefix followed by maximal disjoint suffix."},
    {"peel", (PyCFunction)(void (*)(void))peel, METH_FASTCALL,
     "Compatibility cuts on matching 32-unit blocks."},
    {NULL, NULL, 0, NULL}
};
static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "_fastdiff", .m_size = -1, .m_methods = methods
};

PyMODINIT_FUNC PyInit__fastdiff(void) {
    return PyModule_Create(&module);
}
