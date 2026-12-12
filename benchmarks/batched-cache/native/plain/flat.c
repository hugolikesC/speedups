#define PY_SSIZE_T_CLEAN
#include <Python.h>

#ifdef Py_GIL_DISABLED
#error "Build this experiment with ordinary GIL-enabled CPython."
#endif

/* A deliberately small per-list implementation. The wrapper owns a private
   insertion-ordered dictionary of exact string keys. Only the wrapper sees
   the returned dictionary. The tuple contains (new_cache, row). */
static PyObject *serve(PyObject *self, PyObject *args) {
    (void)self;
    PyObject *fn, *batch, *cache, *limit;
    if (!PyArg_UnpackTuple(args, "serve", 4, 4, &fn, &batch, &cache, &limit)) {
        return NULL;
    }
    if (!PyList_CheckExact(batch) || !PyDict_CheckExact(cache) ||
        !PyLong_CheckExact(limit) || !PyCallable_Check(fn)) {
        PyErr_SetString(PyExc_TypeError, "expected callable, plain list, dict and int");
        return NULL;
    }
    /* Larger positive limits are equivalent to PY_SSIZE_T_MAX here. */
    Py_ssize_t k = PyNumber_AsSsize_t(limit, NULL);
    if (k < 1) {
        if (!PyErr_Occurred()) {
            PyErr_SetString(PyExc_ValueError, "capacity must be positive");
        }
        return NULL;
    }
    Py_ssize_t n = PyList_GET_SIZE(batch);
    PyObject *row = PyList_New(0);
    if (!row) {
        return NULL;
    }
    for (Py_ssize_t i = 0; i < n; i++) {
        /* GetItem checks bounds, including if a callback shortened the list.
           Keep an owned key across any operation that might execute Python. */
        PyObject *key = PyList_GetItem(batch, i);
        if (!key) {
            goto fail;
        }
        if (!PyUnicode_CheckExact(key)) {
            PyErr_SetString(PyExc_TypeError, "IDs must be plain strings");
            goto fail;
        }
        Py_INCREF(key);
        PyObject *value = PyDict_GetItemWithError(cache, key);
        if (value) {
            Py_INCREF(value);
            if (PyDict_DelItem(cache, key) < 0) {
                Py_DECREF(value);
                Py_DECREF(key);
                goto fail;
            }
        } else if (PyErr_Occurred()) {
            Py_DECREF(key);
            goto fail;
        } else {
            value = PyObject_CallOneArg(fn, key);
            if (!value) {
                Py_DECREF(key);
                goto fail;
            }
        }
        int failed = PyDict_SetItem(cache, key, value) < 0 || PyList_Append(row, value) < 0;
        Py_DECREF(value);
        Py_DECREF(key);
        if (failed) {
            goto fail;
        }
    }
    if (PyList_GET_SIZE(batch) != n) {
        PyErr_SetString(PyExc_RuntimeError, "input changed size during evaluation");
        goto fail;
    }

    PyObject *next;
    if (PyDict_Size(cache) <= k) {
        next = Py_NewRef(cache);
    } else {
        next = PyDict_New();
        if (!next) {
            goto fail;
        }
        Py_ssize_t skip = PyDict_Size(cache) - k;
        PyObject *key, *value;
        Py_ssize_t pos = 0;
        while (PyDict_Next(cache, &pos, &key, &value)) {
            if (skip > 0) {
                skip--;
                continue;
            }
            if (!PyUnicode_CheckExact(key)) {
                Py_DECREF(next);
                PyErr_SetString(PyExc_TypeError, "invalid cache key");
                goto fail;
            }
            /* Never change the dictionary being traversed. The destination
               contains only exact strings. Borrowed references stay in cache. */
            if (PyDict_SetItem(next, key, value) < 0) {
                Py_DECREF(next);
                goto fail;
            }
        }
    }
    PyObject *result = PyTuple_Pack(2, next, row);
    Py_DECREF(next);
    Py_DECREF(row);
    return result;

fail:
    Py_DECREF(row);
    return NULL;
}

static PyMethodDef methods[] = {
    {"serve", serve, METH_VARARGS, "Internal helper for one complete batch."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT, "_flat", NULL, -1, methods, NULL, NULL, NULL, NULL
};

PyMODINIT_FUNC PyInit__flat(void) {
    return PyModule_Create(&module);
}
