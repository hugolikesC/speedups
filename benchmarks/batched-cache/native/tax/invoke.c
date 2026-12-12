/* One native list loop. The caller supplies either a plain evaluator or an
   already decorated callable. This module has no cache or persistent data. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>

#if PY_VERSION_HEX < 0x030A0000 || defined(Py_GIL_DISABLED)
# error "Use GIL-enabled CPython 3.10 or later"
#endif

static PyObject *serve(PyObject *module, PyObject *args)
{
    (void)module;
    PyObject *fn, *batch;
    if (!PyArg_UnpackTuple(args, "serve", 2, 2, &fn, &batch))
        return NULL;
    if (!PyCallable_Check(fn) || !PyList_CheckExact(batch)) {
        PyErr_SetString(PyExc_TypeError, "expected callable and plain list");
        return NULL;
    }

    const Py_ssize_t n = PyList_GET_SIZE(batch);
    PyObject *row = PyList_New(0);
    if (!row)
        return NULL;
    for (Py_ssize_t i = 0; i < n; i++) {
        /* args owns batch. Recheck bounds on every access, and own the
           string across callbacks, including those that violate the contract. */
        PyObject *key = PyList_GetItem(batch, i);
        if (!key)
            goto fail;
        if (!PyUnicode_CheckExact(key)) {
            PyErr_SetString(PyExc_TypeError, "each request must be a plain string");
            goto fail;
        }
        Py_INCREF(key);
        PyObject *answer = PyObject_CallOneArg(fn, key);
        Py_DECREF(key);
        if (!answer)
            goto fail;
        int status = PyList_Append(row, answer);
        Py_DECREF(answer);
        if (status < 0)
            goto fail;
    }
    if (PyList_GET_SIZE(batch) != n) {
        PyErr_SetString(PyExc_RuntimeError, "input changed size during evaluation");
        goto fail;
    }
    return row;

fail:
    Py_DECREF(row);
    return NULL;
}

static PyMethodDef methods[] = {
    {"serve", serve, METH_VARARGS, "Map a callable over one list of string IDs."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "_invoke",
    .m_size = 0,
    .m_methods = methods,
};

PyMODINIT_FUNC PyInit__invoke(void)
{
    return PyModule_Create(&module);
}
