/* Stable-ABI bridge to StepFast. No interpreter-specific object layouts,
   background worker, cached rule, or generated code held across calls. */
#define PY_SSIZE_T_CLEAN
#define Py_LIMITED_API 0x030A0000
#include <Python.h>
#include "stepfast.h"

static int argument(PyObject *value, int64_t *result) {
    if (!PyLong_CheckExact(value)) {
        PyErr_SetString(PyExc_TypeError, "seed and ticks must be plain integers");
        return 0;
    }
    long long n = PyLong_AsLongLong(value);
    if (n == -1 && PyErr_Occurred()) {
        if (PyErr_ExceptionMatches(PyExc_OverflowError)) {
            PyErr_Clear();
            PyErr_SetString(PyExc_ValueError, "integer does not fit a signed 64-bit value");
        }
        return 0;
    }
    *result = (int64_t)n;
    return 1;
}

static PyObject *evaluate(PyObject *args, int report) {
    PyObject *source, *seed_arg, *ticks_arg;
    if (!PyArg_UnpackTuple(args, report ? "report" : "run", 3, 3,
                           &source, &seed_arg, &ticks_arg)) return NULL;
    int64_t seed, ticks;
    if (!argument(seed_arg, &seed) || !argument(ticks_arg, &ticks)) return NULL;
    if (ticks < 0 || ticks > 100000000) {
        PyErr_SetString(PyExc_ValueError, "ticks outside 0..100000000");
        return NULL;
    }
    PyObject *owned = NULL;
    if (PyUnicode_Check(source)) {
        if (PyUnicode_GetLength(source) > 131072) {
            PyErr_SetString(PyExc_ValueError, "rule file too large");
            return NULL;
        }
        owned = PyUnicode_AsASCIIString(source);
        if (!owned) return NULL;
        source = owned;
    } else if (!PyBytes_CheckExact(source)) {
        PyErr_SetString(PyExc_TypeError, "source must be ASCII text or bytes");
        return NULL;
    }
    char *data;
    Py_ssize_t len;
    if (PyBytes_AsStringAndSize(source, &data, &len) < 0) {
        Py_XDECREF(owned);
        return NULL;
    }
    int64_t result[21] = {0};
    int32_t width;
    /* Only immutable bytes cross the call. They are kept alive by the
       argument tuple or by owned. The engine makes no Python callbacks. */
    Py_BEGIN_ALLOW_THREADS
    width = stepfast_v1((const uint8_t *)data, (size_t)len, seed, ticks, result);
    Py_END_ALLOW_THREADS
    Py_XDECREF(owned);
    if (width < 1 || width > 16) {
        if (width == -1 || width == -2)
            PyErr_SetString(PyExc_ValueError, "invalid rule, arithmetic error or work limit exceeded");
        else
            PyErr_SetString(PyExc_RuntimeError, "StepFast evaluation failed");
        return NULL;
    }
    int64_t remaining = ticks;
    for (int i = 16; i < 20; ++i) {
        if (result[i] < 0 || result[i] > remaining) {
            PyErr_SetString(PyExc_RuntimeError, "invalid tick accounting");
            return NULL;
        }
        remaining -= result[i];
    }
    if (remaining || result[20] < 0) {
        PyErr_SetString(PyExc_RuntimeError, "inconsistent work report");
        return NULL;
    }
    PyObject *state = PyTuple_New(width);
    if (!state) return NULL;
    for (int32_t i=0; i<width; ++i) {
        PyObject *field = PyLong_FromLongLong((long long)result[i]);
        if (!field || PyTuple_SetItem(state, i, field) < 0) {
            Py_DECREF(state);
            return NULL;
        }
    }
    if (!report) return state;
    return Py_BuildValue("{s:N,s:L,s:L,s:L,s:L,s:L}",
                         "state", state,
                         "concrete", (long long)result[16],
                         "polynomial", (long long)result[17],
                         "cycle", (long long)result[18],
                         "native", (long long)result[19],
                         "proofs", (long long)result[20]);
}

static PyObject *run_rule(PyObject *self, PyObject *args) {
    (void)self;
    return evaluate(args, 0);
}

static PyObject *report_rule(PyObject *self, PyObject *args) {
    (void)self;
    return evaluate(args, 1);
}

static PyMethodDef methods[] = {
    {"run", run_rule, METH_VARARGS,
     "run(source, seed, ticks) -> tuple of integer state fields."},
    {"report", report_rule, METH_VARARGS,
     "report(source, seed, ticks) -> state and counts of each execution method."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef definition = {
    PyModuleDef_HEAD_INIT,
    "stepfast_native",
    "Evaluate a trusted integer rule from bytes or ASCII text.",
    0, methods, NULL, NULL, NULL, NULL
};

PyMODINIT_FUNC PyInit_stepfast_native(void) {
    return PyModule_Create(&definition);
}
