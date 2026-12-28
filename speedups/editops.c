/* Checked helper loops. Inputs, edits, caches and rollback stay in Python. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <string.h>

#if defined(Py_GIL_DISABLED) && Py_GIL_DISABLED
#  error "requires GIL-enabled CPython"
#endif

static int valid(PyObject *v)
{
    if (PyLong_CheckExact(v) || v == Py_None || PyBool_Check(v)
        || PyUnicode_CheckExact(v) || PyBytes_CheckExact(v)
        || PyFloat_CheckExact(v) || PyComplex_CheckExact(v))
        return 0;
    if (!PyTuple_CheckExact(v)) {
        PyErr_SetString(PyExc_TypeError, "expected plain immutable values");
        return -1;
    }
    if (Py_EnterRecursiveCall(" while validating an immutable value"))
        return -1;
    const Py_ssize_t n = PyTuple_GET_SIZE(v);
    for (Py_ssize_t i = 0; i < n; i++) {
        PyObject *item = PyTuple_GET_ITEM(v, i);
        if ((!PyLong_CheckExact(item) && valid(item) < 0)
            || ((i & 65535) == 65535 && PyErr_CheckSignals() < 0)) {
            Py_LeaveRecursiveCall();
            return -1;
        }
    }
    Py_LeaveRecursiveCall();
    return 0;
}

/* At least one operand is known valid. Never compare an unknown subclass. */
static int same(PyObject *a, PyObject *b)
{
    if (a == b) return 1;
    if (Py_TYPE(a) != Py_TYPE(b)) return 0;
    if (PyTuple_CheckExact(a)) {
        Py_ssize_t n = PyTuple_GET_SIZE(a);
        if (n != PyTuple_GET_SIZE(b)) return 0;
        if (Py_EnterRecursiveCall(" while comparing immutable values"))
            return -1;
        int ok = 1;
        for (Py_ssize_t i = 0; i < n && ok == 1; i++) {
            PyObject *x = PyTuple_GET_ITEM(a, i), *y = PyTuple_GET_ITEM(b, i);
            if (x != y) ok = same(x, y);
        }
        Py_LeaveRecursiveCall();
        return ok;
    }
    if (PyFloat_CheckExact(a)) {
        double x = PyFloat_AS_DOUBLE(a), y = PyFloat_AS_DOUBLE(b);
        return memcmp(&x, &y, sizeof(double)) == 0;
    }
    if (PyComplex_CheckExact(a)) {
        Py_complex x = PyComplex_AsCComplex(a), y = PyComplex_AsCComplex(b);
        return memcmp(&x.real, &y.real, sizeof(double)) == 0
            && memcmp(&x.imag, &y.imag, sizeof(double)) == 0;
    }
    if (PyLong_CheckExact(a) || PyUnicode_CheckExact(a) || PyBytes_CheckExact(a))
        return PyObject_RichCompareBool(a, b, Py_EQ);
    return 0; /* Distinct bool singletons, or a value outside the supported domain. */
}

static PyObject *check_value(PyObject *self, PyObject *v)
{
    (void)self;
    if (valid(v) < 0) return NULL;
    Py_RETURN_NONE;
}

static PyObject *same_value(PyObject *self, PyObject *args)
{
    (void)self;
    PyObject *a, *b;
    if (!PyArg_UnpackTuple(args, "same", 2, 2, &a, &b)) return NULL;
    int ok = same(a, b);
    return ok < 0 ? NULL : PyBool_FromLong(ok);
}

static PyObject *edges(PyObject *self, PyObject *args)
{
    (void)self;
    PyObject *a, *b;
    if (!PyArg_ParseTuple(args, "O!O!:edges", &PyTuple_Type, &a, &PyTuple_Type, &b))
        return NULL;
    Py_ssize_t m = PyTuple_GET_SIZE(a), n = PyTuple_GET_SIZE(b);
    Py_ssize_t head = 0, tail = 0, limit = m < n ? m : n;
    while (head < limit) {
        PyObject *x = PyTuple_GET_ITEM(a, head), *y = PyTuple_GET_ITEM(b, head);
        if (x != y) {
            int ok = same(x, y);
            if (ok < 0) return NULL;
            if (!ok) break;
        }
        head++;
    }
    while (tail < limit - head) {
        PyObject *x = PyTuple_GET_ITEM(a, m - 1 - tail), *y = PyTuple_GET_ITEM(b, n - 1 - tail);
        if (x != y) {
            int ok = same(x, y);
            if (ok < 0) return NULL;
            if (!ok) break;
        }
        tail++;
    }
    return Py_BuildValue("(nn)", head, tail);
}

/* Keep at most a single block. True denotes an unchanged block, None a
   completely fresh block, a tuple a mixture of values and missing slots. */
static PyObject *retain(PyObject *self, PyObject *args)
{
    (void)self;
    PyObject *a, *b, *values, *missing;
    if (!PyArg_ParseTuple(args, "O!O!OO:retain", &PyTuple_Type, &a, &PyTuple_Type,
                          &b, &values, &missing)) return NULL;
    Py_ssize_t n = PyTuple_GET_SIZE(a);
    if (n != PyTuple_GET_SIZE(b) || n > 32 ||
        (values != Py_None && (!PyTuple_CheckExact(values) || n != PyTuple_GET_SIZE(values)))) {
        PyErr_SetString(PyExc_ValueError, "expected one equal-length block of up to 32 items");
        return NULL;
    }
    unsigned char keep[32];
    Py_ssize_t matching = 0;
    for (Py_ssize_t i = 0; i < n; i++) {
        PyObject *x = PyTuple_GET_ITEM(a, i), *y = PyTuple_GET_ITEM(b, i);
        int ok = x == y ? 1 : same(x, y);
        if (ok < 0) return NULL;
        keep[i] = (unsigned char)ok;
        matching += ok;
    }
    if (matching == n) Py_RETURN_TRUE;
    if (!matching || values == Py_None) Py_RETURN_NONE;
    PyObject *out = PyTuple_New(n);
    if (!out) return NULL;
    for (Py_ssize_t i = 0; i < n; i++) {
        PyObject *item = keep[i] ? PyTuple_GET_ITEM(values, i) : missing;
        PyTuple_SET_ITEM(out, i, Py_NewRef(item));
    }
    return out;
}

static PyObject *cached(PyObject *self, PyObject *args)
{
    (void)self;
    PyObject *items, *pending, *committed;
    if (!PyArg_ParseTuple(args, "O!O!O!:cached", &PyTuple_Type, &items, &PyDict_Type,
                          &pending, &PyDict_Type, &committed)) return NULL;
    Py_ssize_t n = PyTuple_GET_SIZE(items);
    PyObject *out = PyTuple_New(n);
    if (!out) return NULL;
    for (Py_ssize_t i = 0; i < n; i++) {
        PyObject *k = PyTuple_GET_ITEM(items, i);
        if (!(PyLong_CheckExact(k) || PyUnicode_CheckExact(k) || k == Py_None)) {
            Py_DECREF(out);
            Py_RETURN_NONE;
        }
        PyObject *v = PyDict_GetItemWithError(pending, k);
        if (!v && !PyErr_Occurred()) v = PyDict_GetItemWithError(committed, k);
        if (!v) {
            Py_DECREF(out);
            if (PyErr_Occurred()) return NULL;
            Py_RETURN_NONE;
        }
        PyTuple_SET_ITEM(out, i, Py_NewRef(v));
    }
    return out;
}

/* The caller proves the entire block fits in the private pending map.
   Probe decisions and evictions stay in the transaction code. */
static PyObject *memo(PyObject *self, PyObject *args)
{
    (void)self;
    PyObject *fn, *items, *pending, *committed, *stamp;
    if (!PyArg_ParseTuple(args, "OO!O!O!O:memo", &fn, &PyTuple_Type, &items,
                          &PyDict_Type, &pending, &PyDict_Type, &committed, &stamp))
        return NULL;
    Py_ssize_t n = PyTuple_GET_SIZE(items), misses = 0;
    PyObject *out = PyTuple_New(n);
    if (!out) return NULL;
    for (Py_ssize_t i = 0; i < n; i++) {
        PyObject *item = PyTuple_GET_ITEM(items, i), *key;
        if (PyLong_CheckExact(item) || PyUnicode_CheckExact(item) || item == Py_None)
            key = Py_NewRef(item);
        else
            key = PyObject_CallOneArg(stamp, item);
        if (!key) goto fail;
        PyObject *v = PyDict_GetItemWithError(pending, key);
        if (!v && !PyErr_Occurred()) v = PyDict_GetItemWithError(committed, key);
        if (v) {
            Py_INCREF(v);
        } else {
            if (!PyErr_Occurred()) v = PyObject_CallOneArg(fn, item);
            if (!v || valid(v) < 0 || PyObject_SetItem(pending, key, v) < 0) {
                Py_XDECREF(v);
                Py_DECREF(key);
                goto fail;
            }
            misses++;
        }
        Py_DECREF(key);
        PyTuple_SET_ITEM(out, i, v);
    }
    PyObject *result = Py_BuildValue("(On)", out, misses);
    Py_DECREF(out);
    return result;
fail:
    Py_DECREF(out);
    return NULL;
}

static PyObject *project(PyObject *self, PyObject *args)
{
    (void)self;
    PyObject *fn, *items;
    if (!PyArg_ParseTuple(args, "OO!:project", &fn, &PyTuple_Type, &items)) return NULL;
    Py_ssize_t n = PyTuple_GET_SIZE(items);
    PyObject *out = PyTuple_New(n);
    if (!out) return NULL;
    for (Py_ssize_t i = 0; i < n; i++) {
        PyObject *v = PyObject_CallOneArg(fn, PyTuple_GET_ITEM(items, i));
        if (!v || valid(v) < 0) {
            Py_XDECREF(v);
            Py_DECREF(out);
            return NULL;
        }
        PyTuple_SET_ITEM(out, i, v);
    }
    return out;
}

static PyObject *fold(PyObject *self, PyObject *args)
{
    (void)self;
    PyObject *fn, *values;
    if (!PyArg_ParseTuple(args, "OO!:fold", &fn, &PyTuple_Type, &values)) return NULL;
    Py_ssize_t n = PyTuple_GET_SIZE(values);
    if (!n) {
        PyErr_SetString(PyExc_ValueError, "empty block");
        return NULL;
    }
    PyObject *result = Py_NewRef(PyTuple_GET_ITEM(values, 0));
    for (Py_ssize_t i = 1; i < n; i++) {
        PyObject *pair[] = {result, PyTuple_GET_ITEM(values, i)};
        PyObject *next = PyObject_Vectorcall(fn, pair, 2, NULL);
        Py_DECREF(result);
        if (!next || valid(next) < 0) {
            Py_XDECREF(next);
            return NULL;
        }
        result = next;
    }
    return result;
}

static PyMethodDef methods[] = {
    {"check", check_value, METH_O, NULL},
    {"same", same_value, METH_VARARGS, NULL},
    {"edges", edges, METH_VARARGS, NULL},
    {"retain", retain, METH_VARARGS, NULL},
    {"cached", cached, METH_VARARGS, NULL},
    {"memo", memo, METH_VARARGS, NULL},
    {"project", project, METH_VARARGS, NULL},
    {"fold", fold, METH_VARARGS, NULL},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT, "_editops", NULL, 0, methods, NULL, NULL, NULL, NULL
};

PyMODINIT_FUNC PyInit__editops(void)
{
    return PyModule_Create(&module);
}
