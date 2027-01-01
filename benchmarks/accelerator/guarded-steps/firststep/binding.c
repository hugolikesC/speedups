/* CPython 3.10 stable ABI bridge for trusted FirstStep source. */
#define PY_SSIZE_T_CLEAN
#define Py_LIMITED_API 0x030A0000
#include <Python.h>
#include <limits.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern int32_t firststep_v1(uint32_t mode, const uint8_t *source, size_t nsource,
                            const uint8_t *name, size_t nname,
                            const int64_t *args, size_t nargs,
                            const uint8_t *data, size_t ndata, int64_t *out);

static int integer(PyObject *obj, int64_t *result) {
    if (!PyLong_CheckExact(obj)) {
        PyErr_SetString(PyExc_TypeError, "expected a plain integer");
        return 0;
    }
    int overflow = 0;
    long long n = PyLong_AsLongLongAndOverflow(obj, &overflow);
    if (n == -1 && PyErr_Occurred()) return 0;
#if LLONG_MAX > INT64_MAX
    if (n < INT64_MIN || n > INT64_MAX) overflow = 1;
#endif
    if (overflow) {
        PyErr_SetString(PyExc_ValueError, "integer outside signed 64-bit range");
        return 0;
    }
    *result = (int64_t)n;
    return 1;
}

/* Only called for exact bytes objects. Embedded zeros in input data are valid. */
static int bytes_view(PyObject *obj, const uint8_t **ptr, size_t *len) {
    char *p;
    Py_ssize_t n;
    if (PyBytes_AsStringAndSize(obj, &p, &n) < 0) return 0;
    *ptr = (const uint8_t *)p;
    *len = (size_t)n;
    return 1;
}

static int ascii_view(PyObject *obj, int is_name, const uint8_t **ptr, size_t *len) {
    const size_t limit = is_name ? 128 : 131072;
    if (PyUnicode_CheckExact(obj)) {
        Py_ssize_t chars = PyUnicode_GetLength(obj);
        if (chars < 0) return 0;
        if (!chars || (size_t)chars > limit) goto bad_length;
        Py_ssize_t n;
        const char *p = PyUnicode_AsUTF8AndSize(obj, &n);
        if (!p) {
            if (!PyErr_ExceptionMatches(PyExc_UnicodeError)) return 0;
            PyErr_Clear();
            goto bad_text;
        }
        if (n != chars || memchr(p, 0, (size_t)n)) goto bad_text;
        *ptr = (const uint8_t *)p;
        *len = (size_t)n;
        return 1;
    }
    if (!is_name && PyBytes_CheckExact(obj)) {
        if (!bytes_view(obj, ptr, len)) return 0;
        if (!*len || *len > limit) goto bad_length;
        for (size_t i = 0; i < *len; ++i) {
            if (!(*ptr)[i] || (*ptr)[i] > 127) goto bad_text;
        }
        return 1;
    }
    PyErr_SetString(PyExc_TypeError, is_name ? "name must be a plain str"
                                             : "source must be a plain str or bytes");
    return 0;
bad_length:
    PyErr_SetString(PyExc_ValueError, is_name ? "name length must be 1 to 128"
                                              : "source length must be 1 to 131072");
    return 0;
bad_text:
    PyErr_SetString(PyExc_ValueError, "source and name must be ASCII without NUL");
    return 0;
}

static PyObject *numbers(const int64_t *values, Py_ssize_t count) {
    PyObject *tuple = PyTuple_New(count);
    if (!tuple) return NULL;
    for (Py_ssize_t i = 0; i < count; ++i) {
        PyObject *item = PyLong_FromLongLong((long long)values[i]);
        if (!item || PyTuple_SetItem(tuple, i, item) < 0) {
            Py_DECREF(tuple);
            return NULL;
        }
    }
    return tuple;
}

static PyObject *decode(int32_t status, const int64_t out[24], int report) {
    if (status != 0) {
        if (status == 1)
            PyErr_SetString(PyExc_ValueError, "invalid FirstStep request");
        else if (status == 2)
            PyErr_SetString(PyExc_ValueError, "unsupported program or arithmetic failure");
        else
            PyErr_SetString(PyExc_RuntimeError, "FirstStep internal failure");
        return NULL;
    }
    /* Validate every metadata field, even when the caller only wants the answer. */
    if (out[0] < 1 || out[0] > 16 || (out[1] != 0 && out[1] != 1)
        || (!out[1] && out[0] != 1) || out[18] < 0 || out[18] > 100) {
        PyErr_SetString(PyExc_RuntimeError, "invalid FirstStep result metadata");
        return NULL;
    }
    for (size_t i = 19; i < 24; ++i) {
        if (out[i] < 0) {
            PyErr_SetString(PyExc_RuntimeError, "invalid FirstStep work count");
            return NULL;
        }
    }
    PyObject *answer = out[1] ? numbers(out + 2, (Py_ssize_t)out[0])
                              : PyLong_FromLongLong((long long)out[2]);
    if (!answer || !report) return answer;
    PyObject *counts = numbers(out + 19, 5);
    if (!counts) {
        Py_DECREF(answer);
        return NULL;
    }
    return Py_BuildValue("(NLN)", answer, (long long)out[18], counts);
}

static PyObject *evaluate(PyObject *args, int step, int report) {
    Py_ssize_t argc = PyTuple_Size(args);
    if (argc < 0) return NULL;
    if ((step && argc != 3) || (!step && argc < 2)) {
        PyErr_SetString(PyExc_TypeError, step ? "expected source, seed, ticks"
                                              : "expected source, name and optional arguments");
        return NULL;
    }
    const uint8_t *source, *name = NULL, *data = NULL;
    size_t nsource, nname = 0, ndata = 0;
    if (!ascii_view(PyTuple_GetItem(args, 0), 0, &source, &nsource)) return NULL;

    uint32_t mode = 2;
    Py_ssize_t start = 1;
    if (!step) {
        if (!ascii_view(PyTuple_GetItem(args, 1), 1, &name, &nname)) return NULL;
        mode = 0;
        start = 2;
        if (argc > 2 && PyBytes_CheckExact(PyTuple_GetItem(args, 2))) {
            if (argc != 4) {
                PyErr_SetString(PyExc_TypeError, "expected source, name, data, seed");
                return NULL;
            }
            mode = 1;
            start = 3;
            if (!bytes_view(PyTuple_GetItem(args, 2), &data, &ndata)) return NULL;
            if (ndata > 100000000) {
                PyErr_SetString(PyExc_ValueError, "byte input exceeds 100000000 bytes");
                return NULL;
            }
        }
    }
    Py_ssize_t nargs = argc - start;
    if (nargs > 16) {
        PyErr_SetString(PyExc_ValueError, "at most 16 integer arguments are supported");
        return NULL;
    }
    int64_t values[16];
    for (Py_ssize_t i = 0; i < nargs; ++i) {
        if (!integer(PyTuple_GetItem(args, start + i), &values[i])) return NULL;
    }
    int64_t out[24] = {0};
    out[1] = -1;
    for (size_t i = 18; i < 24; ++i) out[i] = -1;

    /* Hold the GIL. The argument tuple owns all borrowed source, name and
       data buffers for the entire call, including empty byte strings. */
    int32_t status = firststep_v1(mode, source, nsource, name, nname,
                                  nargs ? values : NULL, (size_t)nargs, data, ndata, out);
    return decode(status, out, report);
}

static PyObject *run(PyObject *self, PyObject *args) {
    (void)self;
    return evaluate(args, 0, 0);
}

static PyObject *report(PyObject *self, PyObject *args) {
    (void)self;
    return evaluate(args, 0, 1);
}

static PyObject *step(PyObject *self, PyObject *args) {
    (void)self;
    return evaluate(args, 1, 0);
}

static PyObject *step_report(PyObject *self, PyObject *args) {
    (void)self;
    return evaluate(args, 1, 1);
}

static PyMethodDef methods[] = {
    {"run", run, METH_VARARGS, "run(source, name, *args) -> answer"},
    {"report", report, METH_VARARGS, "report(source, name, *args) -> (answer, route_id, counts)"},
    {"step", step, METH_VARARGS, "step(source, seed, ticks) -> answer"},
    {"step_report", step_report, METH_VARARGS,
     "step_report(source, seed, ticks) -> (answer, route_id, counts)"},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    "firststep",
    "Run trusted integer range loops, byte loops and step rules.",
    0, methods, NULL, NULL, NULL, NULL
};

PyMODINIT_FUNC PyInit_firststep(void) {
    return PyModule_Create(&module);
}
