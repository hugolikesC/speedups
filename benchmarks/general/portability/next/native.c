/* Trusted integer tuple batches, the portability study's C11 comparison. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdint.h>

enum { MAX_READ = 768, MAX_FIND = 2048, MAX_REQUESTS = 96, WIDTH = 20 };

static int invalid(const char *message) {
    PyErr_SetString(PyExc_ValueError, message);
    return -1;
}

static int arguments(PyObject *args, PyObject **fn, PyObject **rows, PyObject **queries,
                     int finding) {
    if (!PyArg_ParseTuple(args, "OOO", fn, rows, queries)) return -1;
    if (!PyCallable_Check(*fn) || !PyTuple_CheckExact(*rows) || !PyTuple_CheckExact(*queries))
        return invalid("expected callback, tuple rows and tuple requests");
    Py_ssize_t n = PyTuple_GET_SIZE(*rows), q = PyTuple_GET_SIZE(*queries);
    if (n < 1 || n > (finding ? MAX_FIND : MAX_READ) || q > (finding ? MAX_REQUESTS : 0))
        return invalid("batch dimensions");
    return 0;
}

/* READ. Proxy only the first row and, when useful, one row of each repeated group. */
typedef struct {
    PyObject_HEAD
    PyObject *row;
    uint32_t mask;
} Probe;

static PyObject *read_field(PyObject *obj, PyObject *key) {
    Probe *p = (Probe *)obj;
    if (!PyLong_CheckExact(key)) {
        PyErr_SetString(PyExc_TypeError, "indexed reads only");
        return NULL;
    }
    Py_ssize_t i = PyLong_AsSsize_t(key);
    if (i == -1 && PyErr_Occurred()) return NULL;
    Py_ssize_t size = PyTuple_GET_SIZE(p->row);
    if (i < 0) i += size;
    if (i < 0 || i >= size) {
        PyErr_SetString(PyExc_IndexError, "column");
        return NULL;
    }
    p->mask |= UINT32_C(1) << i;
    return Py_NewRef(PyTuple_GET_ITEM(p->row, i));
}

static void drop_probe(PyObject *obj) {
    Py_DECREF(((Probe *)obj)->row);
    PyObject_Del(obj);
}

static PyMappingMethods probe_map = { .mp_subscript = read_field };
static PyTypeObject probe_type = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "_portbulk.Probe",
    .tp_basicsize = sizeof(Probe),
    .tp_flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_DISALLOW_INSTANTIATION,
    .tp_dealloc = drop_probe,
    .tp_as_mapping = &probe_map,
};

static PyObject *observe(PyObject *fn, PyObject *row, uint32_t *mask) {
    Probe *p = PyObject_New(Probe, &probe_type);
    if (!p) return NULL;
    p->row = Py_NewRef(row);
    p->mask = 0;
    PyObject *answer = PyObject_CallOneArg(fn, (PyObject *)p);
    *mask = p->mask;
    Py_DECREF(p);
    return answer;
}

static int same_projection(PyObject *a, PyObject *b, int *cols, int count) {
    for (int j = 0; j < count; ++j) {
        PyObject *x = PyTuple_GET_ITEM(a, cols[j]), *y = PyTuple_GET_ITEM(b, cols[j]);
        if (x != y) {
            int equal = PyObject_RichCompareBool(x, y, Py_EQ);
            if (equal <= 0) return equal;
        }
    }
    return 1;
}

/* Slots identify original representative rows. Hash matches always require equality. */
static int group_rows(PyObject *rows, int n, uint32_t mask, uint16_t *owner,
                      uint8_t *repeated) {
    int cols[WIDTH], count = 0, groups = 0;
    for (int j = 0; j < WIDTH; ++j)
        if (mask & (UINT32_C(1) << j)) cols[count++] = j;
    uint16_t slots[2048] = {0};
    uint32_t tags[MAX_READ];
    for (int i = 0; i < n; ++i) {
        PyObject *row = PyTuple_GET_ITEM(rows, i);
        uint32_t h = 0;
        for (int j = 0; j < count; ++j) {
            PyObject *field = PyTuple_GET_ITEM(row, cols[j]);
            if (!PyLong_CheckExact(field)) return invalid("expected integer field");
            Py_hash_t value = PyObject_Hash(field);
            if (value == -1) return -1;
            h = (h ^ (uint32_t)value) * UINT32_C(2654435761);
        }
        uint32_t pos = h >> 21;
        int previous = i;
        while (slots[pos]) {
            int k = slots[pos] - 1;
            if (tags[k] == h) {
                int equal = same_projection(row, PyTuple_GET_ITEM(rows, k), cols, count);
                if (equal < 0) return -1;
                if (equal) {
                    previous = k;
                    repeated[k] = 1;
                    break;
                }
            }
            pos = (pos + 1) & 2047;
        }
        owner[i] = (uint16_t)previous;
        if (previous == i) {
            slots[pos] = (uint16_t)(i + 1);
            tags[i] = h;
            ++groups;
        }
        /* Static cost gate. No assumption about the unexamined rows. */
        if ((i == 23 && groups > 18) || groups * 3 > n) return 0;
    }
    return 1;
}

static PyObject *map_rows(PyObject *args, int adaptive) {
    PyObject *fn, *rows, *queries;
    if (arguments(args, &fn, &rows, &queries, 0) < 0) return NULL;
    const int n = (int)PyTuple_GET_SIZE(rows);
    Py_ssize_t width = 0;
    for (int i = 0; i < n; ++i) {
        PyObject *row = PyTuple_GET_ITEM(rows, i);
        if (!PyTuple_CheckExact(row) || PyTuple_GET_SIZE(row) > WIDTH ||
            (i && PyTuple_GET_SIZE(row) != width)) {
            invalid("row width or type");
            return NULL;
        }
        width = PyTuple_GET_SIZE(row);
    }
    PyObject *out = PyTuple_New(n);
    if (!out) return NULL;
    int start = 0;
    if (adaptive) {
        uint32_t mask;
        PyObject *first = observe(fn, PyTuple_GET_ITEM(rows, 0), &mask);
        if (!first) goto fail;
        PyTuple_SET_ITEM(out, 0, first);
        start = 1;
        if (!mask) {
            for (int i = 1; i < n; ++i) PyTuple_SET_ITEM(out, i, Py_NewRef(first));
            return out;
        }
        uint16_t owner[MAX_READ];
        uint8_t repeated[MAX_READ] = {0};
        int grouped = group_rows(rows, n, mask, owner, repeated);
        if (grouped < 0) goto fail;
        if (grouped) {
            for (int i = 1; i < n; ++i) {
                int k = owner[i];
                PyObject *value, *row = PyTuple_GET_ITEM(rows, i);
                if (k == i && repeated[i]) {
                    uint32_t used;
                    value = observe(fn, row, &used);
                    if (used & ~mask) repeated[i] = 0;
                } else if (k < i && repeated[k]) {
                    value = Py_NewRef(PyTuple_GET_ITEM(out, k));
                } else {
                    value = PyObject_CallOneArg(fn, row);
                }
                if (!value) goto fail;
                PyTuple_SET_ITEM(out, i, value);
            }
            return out;
        }
    }
    for (int i = start; i < n; ++i) {
        PyObject *value = PyObject_CallOneArg(fn, PyTuple_GET_ITEM(rows, i));
        if (!value) goto fail;
        PyTuple_SET_ITEM(out, i, value);
    }
    return out;
fail:
    Py_DECREF(out);
    return NULL;
}

/* FIND. Exact arbitrary-size Python integers, stored only for requested keys. */
typedef struct {
    PyObject *key;       /* Borrowed from the request tuple throughout the call. */
    Py_hash_t hash;
    Py_ssize_t first;
} Slot;

static Slot *probe(Slot *table, PyObject *key) {
    if (!PyLong_CheckExact(key)) {
        invalid("integer projection or request required");
        return NULL;
    }
    Py_hash_t h = PyObject_Hash(key);
    if (h == -1) return NULL;
    uint64_t pos = ((uint64_t)h * UINT64_C(11400714819323198485)) >> 56;
    while (table[pos].key) {
        if (table[pos].hash == h) {
            int match = PyObject_RichCompareBool(table[pos].key, key, Py_EQ);
            if (match < 0) return NULL;
            if (match) return &table[pos];
        }
        pos = (pos + 1) & 255;
    }
    table[pos].hash = h;
    return &table[pos];
}

static PyObject *find_rows(PyObject *args, int early) {
    PyObject *fn, *rows, *queries;
    if (arguments(args, &fn, &rows, &queries, 1) < 0) return NULL;
    Py_ssize_t n = PyTuple_GET_SIZE(rows), q = PyTuple_GET_SIZE(queries);
    Slot table[256] = {0}, *request[MAX_REQUESTS];
    int left = 0;
    for (Py_ssize_t i = 0; i < q; ++i) {
        PyObject *key = PyTuple_GET_ITEM(queries, i);
        Slot *s = probe(table, key);
        if (!s) return NULL;
        if (!s->key) {
            s->key = key;
            s->first = -1;
            ++left;
        }
        request[i] = s;
    }
    for (Py_ssize_t i = 0; i < n; ++i) {
        PyObject *key = PyObject_CallOneArg(fn, PyTuple_GET_ITEM(rows, i));
        if (!key) return NULL;
        Slot *s = probe(table, key);
        Py_DECREF(key);
        if (!s) return NULL;
        if (s->key && s->first == -1) {
            s->first = i;
            if (--left == 0 && early) break;
        }
    }
    PyObject *out = PyTuple_New(q);
    if (!out) return NULL;
    for (Py_ssize_t i = 0; i < q; ++i) {
        PyObject *v = PyLong_FromSsize_t(request[i]->first);
        if (!v) {
            Py_DECREF(out);
            return NULL;
        }
        PyTuple_SET_ITEM(out, i, v);
    }
    return out;
}

static PyObject *read_fast(PyObject *self, PyObject *args) { return map_rows(args, 1); }
static PyObject *read_flat(PyObject *self, PyObject *args) { return map_rows(args, 0); }
static PyObject *find_fast(PyObject *self, PyObject *args) { return find_rows(args, 1); }
static PyObject *find_flat(PyObject *self, PyObject *args) { return find_rows(args, 0); }

static PyMethodDef methods[] = {
    {"read", read_fast, METH_VARARGS, NULL},
    {"flat_read", read_flat, METH_VARARGS, NULL},
    {"find", find_fast, METH_VARARGS, NULL},
    {"flat_find", find_flat, METH_VARARGS, NULL},
    {NULL, NULL, 0, NULL}
};
static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "_portbulk", .m_size = -1, .m_methods = methods
};
PyMODINIT_FUNC PyInit__portbulk(void) {
    if (PyType_Ready(&probe_type) < 0) return NULL;
    return PyModule_Create(&module);
}
