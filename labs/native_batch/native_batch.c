/* CPython 3.10-3.15, GIL builds. Only documented C APIs. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>

#if PY_MAJOR_VERSION != 3 || PY_MINOR_VERSION < 10 || PY_MINOR_VERSION > 15
#  error "Requires CPython 3.10-3.15"
#endif
#if defined(Py_GIL_DISABLED) && Py_GIL_DISABLED
#  error "Free-threaded builds are unsupported"
#endif

/* Return a new reference on a hit, NULL with no exception on a miss. */
static inline PyObject *
lookup(PyObject *dict, PyObject *key)
{
#if PY_VERSION_HEX >= 0x030D0000
    PyObject *answer = NULL;
    if (PyDict_GetItemRef(dict, key, &answer) < 0)
        return NULL;
    return answer;
#else
    /* No Python call between obtaining and owning this reference. */
    return Py_XNewRef(PyDict_GetItemWithError(dict, key));
#endif
}

static PyObject *
batch(PyObject *fn, PyObject *rows, PyObject *keyfn, int reuse)
{
    if (!PyList_CheckExact(rows)) {
        PyErr_SetString(PyExc_TypeError, "rows must be an exact list");
        return NULL;
    }
    if (!PyCallable_Check(fn) || (keyfn != Py_None && !PyCallable_Check(keyfn))) {
        PyErr_SetString(PyExc_TypeError, "fn and any key function must be callable");
        return NULL;
    }

    Py_ssize_t n = PyList_GET_SIZE(rows);
    if (n == 0)
        return PyList_New(0);
    if (n > PY_SSIZE_T_MAX / (Py_ssize_t)sizeof(PyObject *))
        return PyErr_NoMemory();

    /* One private array. Initially all entries own input references. Replace
       each by an owned answer as it succeeds. No input slot, iterator or
       pointer into a list is used across a callback. */
    PyObject **items = PyMem_New(PyObject *, n);
    if (items == NULL)
        return PyErr_NoMemory();
    if (PyList_GET_SIZE(rows) != n) {
        PyMem_Free(items);
        PyErr_SetString(PyExc_RuntimeError, "list changed before snapshot");
        return NULL;
    }
    for (Py_ssize_t i = 0; i < n; i++)
        items[i] = Py_NewRef(PyList_GET_ITEM(rows, i));

    Py_INCREF(fn);
    Py_INCREF(keyfn);
    PyObject *dict = NULL;
    PyObject *projected = NULL;
    PyObject *pending = NULL;
    if (!reuse) {
        for (Py_ssize_t i = 0; i < n; i++) {
            if ((i & 4095) == 0 && PyErr_CheckSignals() < 0)
                goto fail;
            PyObject *row = items[i];
            PyObject *value = PyObject_CallOneArg(fn, row);
            if (value == NULL)
                goto fail;
            items[i] = value;
            Py_DECREF(row);
        }
    }
    else {
        dict = PyDict_New();
        if (dict == NULL)
            goto fail;
        PyTypeObject *kind = NULL;
        for (Py_ssize_t i = 0; i < n; i++) {
            if ((i & 4095) == 0 && PyErr_CheckSignals() < 0)
                goto fail;
            PyObject *row = items[i];
            PyObject *key = row;
            if (keyfn != Py_None) {
                projected = PyObject_CallOneArg(keyfn, row);
                if (projected == NULL)
                    goto fail;
                key = projected;
            }
            if (kind == NULL) {
                if (!PyLong_CheckExact(key) && !PyUnicode_CheckExact(key)
                    && !PyBytes_CheckExact(key)) {
                    PyErr_SetString(PyExc_TypeError, "key must be an exact int, str or bytes");
                    goto fail;
                }
                kind = Py_TYPE(key); /* one of three static builtin types */
            }
            else if (!Py_IS_TYPE(key, kind)) {
                PyErr_SetString(PyExc_TypeError, "all keys must have the same exact type");
                goto fail;
            }
            pending = lookup(dict, key);
            if (pending == NULL) {
                if (PyErr_Occurred())
                    goto fail;
                pending = PyObject_CallOneArg(fn, row);
                if (pending == NULL || PyDict_SetItem(dict, key, pending) < 0)
                    goto fail;
            }
            items[i] = pending;
            pending = NULL;
            Py_CLEAR(projected);
            Py_DECREF(row);
        }
        Py_CLEAR(dict);
    }

    /* No partially filled Python list exists during any callback. */
    PyObject *out = PyList_New(n);
    if (out == NULL)
        goto fail;
    for (Py_ssize_t i = 0; i < n; i++)
        PyList_SET_ITEM(out, i, items[i]); /* steals the owned reference */
    PyMem_Free(items);
    Py_DECREF(keyfn);
    Py_DECREF(fn);
    return out;

fail:
    {
        /* Releasing rows and answers can run finalizers. Keep the error. */
#if PY_VERSION_HEX >= 0x030C0000
        PyObject *error = PyErr_GetRaisedException();
#else
        PyObject *type, *value, *trace;
        PyErr_Fetch(&type, &value, &trace);
#endif
        Py_XDECREF(pending);
        Py_XDECREF(projected);
        Py_XDECREF(dict);
        for (Py_ssize_t i = 0; i < n; i++)
            Py_DECREF(items[i]);
        PyMem_Free(items);
        Py_DECREF(keyfn);
        Py_DECREF(fn);
#if PY_VERSION_HEX >= 0x030C0000
        PyErr_SetRaisedException(error);
#else
        PyErr_Restore(type, value, trace);
#endif
        return NULL;
    }
}

static PyObject *
direct(PyObject *self, PyObject *args)
{
    PyObject *fn, *rows;
    (void)self;
    if (!PyArg_ParseTuple(args, "OO:direct", &fn, &rows))
        return NULL;
    return batch(fn, rows, Py_None, 0);
}

static PyObject *
reuse(PyObject *self, PyObject *args, PyObject *kwargs)
{
    static char *names[] = {"fn", "rows", "key", NULL};
    PyObject *fn, *rows, *key = Py_None;
    (void)self;
    if (!PyArg_ParseTupleAndKeywords(args, kwargs, "OO|$O:reuse", names,
                                     &fn, &rows, &key))
        return NULL;
    return batch(fn, rows, key, 1);
}

static PyMethodDef methods[] = {
    {"direct", direct, METH_VARARGS,
     "direct(fn, rows, /) -> list. Call fn once per position of an exact list."},
    {"reuse", (PyCFunction)(void(*)(void))reuse, METH_VARARGS | METH_KEYWORDS,
     "reuse(fn, rows, *, key=None) -> list. Share answers within this call."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT, "_native_batch", "Optional native batch loops.",
    -1, methods, NULL, NULL, NULL, NULL
};

PyMODINIT_FUNC
PyInit__native_batch(void)
{
    return PyModule_Create(&module);
}
