// Optional CPython 3.10+ preflight for strings, bytes and small flat tuples.
// The function never hashes or compares input values. Return None for a case
// that must pass through the Python reference validator.
#define PY_SSIZE_T_CLEAN
#include <Python.h>

static int member(PyObject *value, Py_ssize_t limit) {
    if (PyUnicode_CheckExact(value)) return PyUnicode_GET_LENGTH(value) <= limit;
    if (PyBytes_CheckExact(value)) return PyBytes_GET_SIZE(value) <= limit;
    if (PyLong_CheckExact(value)) {
        int overflow = 0;
        (void)PyLong_AsLongLongAndOverflow(value, &overflow);
        if (PyErr_Occurred()) return -1;
        return overflow ? 2 : 1;
    }
    return value == Py_None || PyBool_Check(value) || PyFloat_CheckExact(value);
}

static PyObject *within(PyObject *self, PyObject *args) {
    PyObject *seq, *family;
    Py_ssize_t limit;
    (void)self;
    if (!PyArg_ParseTuple(args, "OOn:within", &seq, &family, &limit)) return NULL;
    if (!PyList_CheckExact(seq) && !PyTuple_CheckExact(seq)) Py_RETURN_NONE;
    const Py_ssize_t n = PySequence_Fast_GET_SIZE(seq);
    PyObject **values = PySequence_Fast_ITEMS(seq);
    if (family == (PyObject *)&PyUnicode_Type) {
        for (Py_ssize_t i = 0; i < n; ++i) {
            if (!PyUnicode_CheckExact(values[i]) || PyUnicode_GET_LENGTH(values[i]) > limit)
                Py_RETURN_FALSE;
        }
    } else if (family == (PyObject *)&PyBytes_Type) {
        for (Py_ssize_t i = 0; i < n; ++i) {
            if (!PyBytes_CheckExact(values[i]) || PyBytes_GET_SIZE(values[i]) > limit)
                Py_RETURN_FALSE;
        }
    } else if (family == (PyObject *)&PyTuple_Type) {
        for (Py_ssize_t i = 0; i < n; ++i) {
            PyObject *key = values[i];
            if (!PyTuple_CheckExact(key) || PyTuple_GET_SIZE(key) > 8) Py_RETURN_FALSE;
            for (Py_ssize_t j = 0; j < PyTuple_GET_SIZE(key); ++j) {
                int accepted = member(PyTuple_GET_ITEM(key, j), limit);
                if (accepted < 0) return NULL;
                if (accepted == 2) Py_RETURN_NONE;
                if (!accepted) Py_RETURN_FALSE;
            }
        }
    } else {
        Py_RETURN_NONE;
    }
    Py_RETURN_TRUE;
}

// A known text dictionary can supply a whole chunk without Python calls.
// Missing keys defer to the ordinary path. No job runs in this speculative pass.
static PyObject *known_text(PyObject *self, PyObject *args) {
    PyObject *memo, *seq;
    (void)self;
    if (!PyArg_ParseTuple(args, "OO:known_text", &memo, &seq)) return NULL;
    if (!PyDict_Check(memo) || (!PyList_CheckExact(seq) && !PyTuple_CheckExact(seq)))
        Py_RETURN_NONE;
    PyObject *keys = PySequence_Tuple(seq);
    if (!keys) return NULL;
    const Py_ssize_t n = PyTuple_GET_SIZE(keys);
    PyObject *out = PyList_New(n);
    if (!out) {
        Py_DECREF(keys);
        return NULL;
    }
    Py_ssize_t pos = 0;
    PyObject *key;
    while (PyDict_Next(memo, &pos, &key, NULL))
        if (!PyUnicode_CheckExact(key)) goto fallback;
    for (Py_ssize_t i = 0; i < n; ++i) {
        key = PyTuple_GET_ITEM(keys, i);
        if (!PyUnicode_CheckExact(key)) goto fallback;
        PyObject *value = PyDict_GetItemWithError(memo, key);
        if (!value) goto fallback;
        Py_INCREF(value);
        PyList_SET_ITEM(out, i, value);
    }
    Py_DECREF(keys);
    return out;
fallback:
    Py_DECREF(out);
    Py_DECREF(keys);
    if (PyErr_Occurred()) return NULL;
    Py_RETURN_NONE;
}

static PyMethodDef methods[] = {
    {"known_text", known_text, METH_VARARGS, "Gather existing values or return None."},
    {"within", within, METH_VARARGS, "Validate a batch or defer to Python."},
    {NULL, NULL, 0, NULL}
};
static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT, "_guard_keys", NULL, -1, methods,
    NULL, NULL, NULL, NULL
};
PyMODINIT_FUNC PyInit__guard_keys(void) { return PyModule_Create(&module); }
